# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError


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
    model_name = fields.Char('关联业务模型', required=True)
    record_id = fields.Integer('记录ID', required=True)

    # 唯一约束确保不重复关联
    _sql_constraints = [
        ('unique_log_record',
         'unique(log_id, model_name, record_id)',
         '该记录已关联至日志!')
    ]

    # 新增计算字段
    display_name = fields.Char(
        string='记录名称',
        compute='_compute_display_name',
        store=False
    )

    # 计算显示名称
    @api.depends('model_name', 'record_id')
    def _compute_display_name(self):
        for ref in self:
            try:
                model = self.env[ref.model_name]
                record = model.browse(ref.record_id)
                ref.display_name = record.display_name or f"{ref.model_name}-{ref.record_id}"
            except Exception:
                ref.display_name = f"无效记录({ref.model_name}-{ref.record_id})"

    # 新增功能字段和方法
    open_button = fields.Char(
        string='打开记录',
        compute='_compute_open_button',
        readonly=True,
        store=False
    )

    @api.depends('model_name', 'record_id')
    def _compute_open_button(self):
        """计算打开按钮的状态"""
        for record in self:
            # 验证模型和记录是否有效
            try:
                model_exists = record.model_name in self.env
                if model_exists:
                    record_exists = self.env[record.model_name].browse(record.record_id).exists()
                    record.open_button = 'valid' if record_exists else 'invalid'
                else:
                    record.open_button = 'invalid'
            except Exception:
                record.open_button = 'invalid'

    def open_related_record(self):
        """打开关联的业务记录"""
        self.ensure_one()
        try:
            # 确保模型存在
            if self.model_name not in self.env:
                raise UserError(f"模型 '{self.model_name}' 不存在")

            # 确保记录存在
            record = self.env[self.model_name].browse(self.record_id)
            if not record.exists():
                raise UserError(f"记录 {self.record_id} 在模型 '{self.model_name}' 中不存在")

            return {
                'type': 'ir.actions.act_window',
                'name': record.display_name,
                'res_model': self.model_name,
                'res_id': self.record_id,
                'view_mode': 'form',
                'target': 'current',
                'context': {'create': False, 'edit': False}
            }
        except Exception as e:
            raise UserError(f"无法打开关联记录: {str(e)}")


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
        string="关联业务模型",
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

    # =============== 新增动作方法 ===============
    def action_view_details(self):
        """查看关联业务记录的详情"""
        self.ensure_one()

        # 检查是否有关联记录
        if not self.reference_ids:
            raise UserError("当前日志未关联任何业务记录！")

        # 获取所有关联记录
        references = self.reference_ids

        # 准备动作参数
        action = {
            'type': 'ir.actions.act_window',
            'name': f'日志关联的业务记录',
            'view_mode': 'list,form',
            'context': {'create': False, 'delete': False},
        }

        # 处理不同模型关联记录
        if len(set(references.mapped('model_name'))) == 1:
            # 如果所有关联记录属于同一模型
            model_name = references[0].model_name
            record_ids = references.mapped('record_id')
            # 处理不同模型关联记录
            action.update({
                'res_model': model_name,
                'domain': [('id', 'in', record_ids)],
                'views': [(False, 'list'), (False, 'form')],
            })
        else:
            # 混合模型时使用中间视图
            action.update({
                'res_model': 'sync.log.reference',
                'domain': [('id', 'in', references.ids)],
                'views': [(False, 'list'), (False, 'form')],
                'context': {'group_by': 'model_name'},
            })

        return action

