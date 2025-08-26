# -*- coding: utf-8 -*-
{
    'name': "同步日志",
    'summary': "同步日志",
    'description': """
    同步日志
    1、记录同步接口的调用日志
    2、记录同步接口的调用结果
    3、记录同步接口的调用时间
    4、记录同步接口的调用人
    5、记录同步接口的调用备注
    更多支持：
    18951631470
    zou.jason@qq.com
    """,

    'author': "Jason Zou",
    "website": "www.duodoo.tech",

    'category': 'oudu',
    'version': '1.0',

    'depends': ['base'],

    'data': [
        'security/ir.model.access.csv',
        'views/sync_log_reference_views.xml',
        'views/sync_log_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    "license": "AGPL-3",
}
