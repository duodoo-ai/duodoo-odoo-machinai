# -*- coding: utf-8 -*-
from odoo import models, fields, api


class SyncLogReference(models.Model):
    """ 日志-业务记录关联中间模型 """
    _name = 'sync.log.reference'
    _description = '日志关联记录'

    # 日志记录关联
    log_id = fields.Many2one(
        'sync.log',
        string='日志记录',
        required=True,
        ondelete='cascade'
    )

    # 业务模型关联
    model_name = fields.Char('业务模型', required=True)
    record_id = fields.Integer('记录ID', required=True)

    # 唯一约束确保不重复关联
    _sql_constraints = [
        ('unique_log_record',
         'unique(log_id, model_name, record_id)',
         '该记录已关联至日志!')
    ]


class SyncLog(models.Model):
    _name = 'sync.log'
    _description = '接口同步日志'
    _order = 'create_date desc'

    # 核心字段
    sync_time = fields.Datetime('同步时间', default=fields.Datetime.now)
    content = fields.Text('日志内容')
    log_level = fields.Selection([
        ('info', '信息'),
        ('warning', '警告'),
        ('error', '错误')
    ], string='日志级别')
    user_id = fields.Many2one('res.users', '操作人', default=lambda self: self.env.user)
    model_name = fields.Char('业务模型')  # 添加这个字段

    # 通过中间表关联业务模型
    reference_ids = fields.One2many(
        'sync.log.reference',
        'log_id',
        string='关联记录'
    )

    # 计算字段：动态显示关联记录
    reference_names = fields.Char(
        string='关联单据',
        compute='_compute_reference_names'
    )

    reference_model = fields.Char(
        string="业务模型",
        compute="_compute_ref_model",
        store=False
    )

    @api.depends('reference_ids')
    def _compute_ref_model(self):
        for log in self:
            models = log.reference_ids.mapped('model_name')
            log.reference_model = ", ".join(set(models)) if models else ""

    @api.depends('reference_ids')
    def _compute_reference_names(self):
        for log in self:
            names = []
            for ref in log.reference_ids:
                try:
                    model = self.env[ref.model_name]
                    record = model.browse(ref.record_id)
                    # 使用name_get方法获取显示名称
                    display_name = record.name_get()
                    if display_name:
                        names.append(f"{display_name[0][1]}({ref.model_name})")
                    else:
                        names.append(f"无效记录({ref.model_name}-{ref.record_id})")
                except:
                    names.append(f"无效记录({ref.model_name}-{ref.record_id})")
            log.reference_names = "; ".join(names) if names else "未关联记录"