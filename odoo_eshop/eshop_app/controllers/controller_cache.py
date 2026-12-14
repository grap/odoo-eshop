from flask import render_template

from ..application import app, cache, conf, redis_client


# ############################################################################
# Account Route
# ############################################################################
@app.route("/cache", methods=["GET", "POST"])
def page_cache():
    all_keys = [key for key in redis_client.scan_iter()]
    # redis_cache = redis.Redis("localhost", 6379,     decode_responses=False)
    # for key in redis_cache.scan_iter(charset='unicode_escape'):
    #     print(key)
    all_data = {}
    all_structure = {}
    for bkey in all_keys:
        key = bkey.decode()
        _args = key[len(conf.get("cache", "cache_key_prefix")) :]

        obj = cache.get(_args)
        if not obj:
            continue
        model_name = obj._name
        if model_name not in all_data:
            all_data[model_name] = {}

        all_data[model_name][obj.id] = {
            _k: getattr(obj, _k) for _k in dir(obj) if not _k.startswith("_")
        }

        if model_name not in all_structure:
            headers = list(all_data[model_name][obj.id].keys())
            for x in ["write_date", "name", "id"]:
                if x in headers:
                    headers.remove(x)
                    if x == "write_date":
                        headers = [x] + sorted(headers)
                    else:
                        headers = [x] + headers

            all_structure[model_name] = headers

    return render_template(
        "cache.html",
        all_data=all_data,
        all_structure=all_structure,
    )
