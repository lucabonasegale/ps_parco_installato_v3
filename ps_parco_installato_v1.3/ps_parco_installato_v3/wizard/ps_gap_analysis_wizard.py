from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PsGapAnalysisWizard(models.TransientModel):
    _name = 'ps3.gap.analysis.wizard'
    _description = 'Gap Analysis v1.3'

    analysis_type = fields.Selection([
        ('missing_module', 'Chi NON ha un modulo specifico'),
        ('missing_product', 'Chi NON ha un prodotto'),
        ('no_active_modules', 'Chi ha il prodotto ma zero moduli attivi'),
    ], string='Tipo Analisi', required=True, default='missing_module')

    product_id = fields.Many2one('ps3.product', string='Prodotto')
    module_id = fields.Many2one(
        'ps3.product.module', string='Modulo',
        domain="[('product_id', '=', product_id)]"
    )
    channel_filter = fields.Selection([
        ('all', 'Tutti'),
        ('direct', 'Solo Diretti'),
        ('swh', 'Solo SWH'),
    ], string='Canale', default='all')

    @api.onchange('product_id')
    def _onchange_product_id(self):
        self.module_id = False

    def action_run_analysis(self):
        if self.analysis_type == 'missing_module':
            return self._run_missing_module()
        elif self.analysis_type == 'missing_product':
            return self._run_missing_product()
        elif self.analysis_type == 'no_active_modules':
            return self._run_no_active_modules()

    def _get_base_domain(self):
        domain = [('state', '=', 'active')]
        if self.channel_filter != 'all':
            domain.append(('channel', '=', self.channel_filter))
        if self.product_id and self.analysis_type != 'missing_product':
            domain.append(('product_id', '=', self.product_id.id))
        return domain

    def _run_missing_module(self):
        if not self.product_id or not self.module_id:
            raise UserError(_('Seleziona un prodotto e un modulo.'))
        all_installations = self.env['ps3.installation'].search(self._get_base_domain())
        missing = []
        for inst in all_installations:
            has_module = any(
                l.module_id.id == self.module_id.id and l.state == 'active'
                for l in inst.module_line_ids
            )
            if not has_module:
                missing.append(inst.partner_id.id)
        return self._open_result(missing,
            f'Chi non ha "{self.module_id.name}" ({self.product_id.name}) – {len(missing)} clienti')

    def _run_missing_product(self):
        if not self.product_id:
            raise UserError(_('Seleziona un prodotto.'))
        with_product = self.env['ps3.installation'].search([
            ('product_id', '=', self.product_id.id), ('state', '=', 'active')
        ]).mapped('partner_id').ids
        all_with_any = self.env['ps3.installation'].search(
            [('state', '=', 'active')]
        ).mapped('partner_id').ids
        missing = list(set(all_with_any) - set(with_product))
        return self._open_result(missing,
            f'Chi non ha "{self.product_id.name}" – {len(missing)} clienti')

    def _run_no_active_modules(self):
        if not self.product_id:
            raise UserError(_('Seleziona un prodotto.'))
        all_installations = self.env['ps3.installation'].search(self._get_base_domain())
        missing = [i.partner_id.id for i in all_installations if i.active_module_count == 0]
        return self._open_result(missing,
            f'Zero moduli attivi su "{self.product_id.name}" – {len(missing)} clienti')

    def _open_result(self, partner_ids, title):
        if not partner_ids:
            raise UserError(_('Nessun cliente trovato con i criteri selezionati.'))
        return {
            'name': title,
            'type': 'ir.actions.act_window',
            'res_model': 'res.partner',
            'view_mode': 'list,form',
            'domain': [('id', 'in', partner_ids)],
            'context': {'create': False, 'delete': False},
            'target': 'current',
        }
