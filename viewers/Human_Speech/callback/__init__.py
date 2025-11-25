from .call_backs import sound_app_callbacks

def register_all_callback_human(app):
   sound_app_callbacks(app)


__all__ = [
    'sound_app_callbacks',
    'register_all_callback_human'
]