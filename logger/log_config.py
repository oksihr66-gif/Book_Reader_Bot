

CONFIG = {
    'version': 1,

    'formatters': {
        'stream_formatter': {
            'format': '{asctime}:{levelname}:{name}:{funcName}:{message}',
            'style': '{',
            'datefmt':'%d.%m.%Y %H:%M:%S'
        },
        'file_formatter': {
            'format': '{asctime}:{levelname}:{name}:{message}',
            'style': '{',
            'datefmt': '%d.%m.%Y %H:%M:%S',
        },
    },



    'handlers': {
        'stream_handler': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'stream_formatter',
            'stream': 'ext://sys.stdout',

        },
        'file_handler': {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'WARNING',
            'formatter': 'file_formatter',
            'filename': 'logs.log',
            'encoding': 'utf-8',
            'maxBytes': 1024 * 1024,
            'backupCount': 5,
        },
    },


    'root': {
            'level': 'DEBUG',
            'handlers': ['stream_handler', 'file_handler'],

    },
}

