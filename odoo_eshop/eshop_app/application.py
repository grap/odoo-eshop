from datetime import timedelta

import redis
from flask import Flask
from flask_babel import Babel
from flask_caching import Cache

from .tools.config import conf

app = Flask(__name__)
app.secret_key = conf.get("flask", "secret_key")
app.debug = conf.get("flask", "debug") == "True"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(
    minutes=int(conf.get("auth", "session_minute"))
)

# Handle Translation / Babel
app.config["BABEL_DEFAULT_LOCALE"] = conf.get("localization", "locale")
babel = Babel(app)


# Handle Cache / Redis
redis_client = redis.Redis(host="localhost", port=6379, db=0)
app.config["CACHE_TYPE"] = "RedisCache"
app.config["CACHE_REDIS_HOST"] = redis_client
app.config["CACHE_DEFAULT_TIMEOUT"] = int(conf.get("cache", "cache_default_timeout"))
app.config["CACHE_KEY_PREFIX"] = conf.get("cache", "cache_key_prefix")

cache = Cache(app)

# Clear Cache and reprefetch data (For test purpose)
# cache.clear()

from .models.models import prefetch_all  # noqa: E402

prefetch_all()
