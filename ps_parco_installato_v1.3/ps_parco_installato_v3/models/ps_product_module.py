from odoo import models, fields


class PsProductModule(models.Model):
    _name = 'ps3.product.module'
    _description = 'Modulo Prodotto PS v1.3'
    _order = 'product_id, name'

    name = fields.Char(string='Nome Modulo', required=True)
    code = fields.Char(string='Codice Modulo', required=True)
    product_id = fields.Many2one(
        'ps3.product', string='Prodotto',
        required=True, ondelete='cascade'
    )
    description = fields.Text(string='Descrizione')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_product_unique', 'unique(code, product_id)',
         'Il codice modulo deve essere univoco per prodotto.')
    ]
