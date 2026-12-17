"""Credentials stay in the backend. No external calls are made on import."""
import json
import urllib.error
import urllib.request
from pathlib import Path


class FirebaseHistory:
    def __init__(self, database_url, credentials_path, root):
        if not database_url.startswith('https://') or not credentials_path:
            raise ValueError('Cần FIREBASE_DATABASE_URL và FIREBASE_SERVICE_ACCOUNT')
        import firebase_admin
        from firebase_admin import credentials, db
        self.app = firebase_admin.initialize_app(credentials.Certificate(str(Path(credentials_path).resolve())),
                                               {'databaseURL': database_url, 'httpTimeout': 10})
        self.root = db.reference(root.strip('/'), app=self.app)

    def save(self, record):
        # Each sample has a unique key. Retrying this record cannot duplicate history.
        self.root.child('history').child(record['id']).set(record)

    def history(self, limit=120):
        values = self.root.child('history').order_by_child('received_at_ms').limit_to_last(limit).get() or {}
        if not isinstance(values, dict):
            return []
        return sorted(values.values(), key=lambda r: r.get('received_at_ms', 0))


def zalo_call(token, method, payload, timeout=12):
    if not token or method not in {'sendMessage', 'getMe', 'getUpdates'}:
        raise ValueError('Thiếu token hoặc API không hợp lệ')
    url = f'https://bot-api.zaloplatforms.com/bot{token}/{method}'
    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.load(response)
    except urllib.error.HTTPError as e:
        # Never log the exception's URL: it contains the bot token.
        raise RuntimeError(f'Zalo HTTP {e.code}; kiểm tra token, người nhận và hạn mức') from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise RuntimeError('Không nhận được phản hồi Zalo; trạng thái gửi có thể chưa xác định') from None
    except (ValueError, TypeError):
        raise RuntimeError('Phản hồi Zalo không phải JSON hợp lệ') from None
    if not isinstance(result, dict) or result.get('ok') is not True:
        code = result.get('error_code', 'unknown') if isinstance(result, dict) else 'unknown'
        raise RuntimeError(f'Zalo từ chối yêu cầu, mã {code}')
    return result


class ZaloNotifier:
    def __init__(self, token, chat_id):
        if not token or not chat_id:
            raise ValueError('Cần ZALO_BOT_TOKEN và ZALO_CHAT_ID')
        self.token, self.chat_id = token, chat_id

    def send(self, message):
        return zalo_call(self.token, 'sendMessage', {'chat_id': self.chat_id, 'text': message})
