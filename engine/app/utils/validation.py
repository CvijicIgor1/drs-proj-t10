import json

from flask import abort, request


def load_body(schema):
    if request.is_json:
        data = request.get_json()
        image = None
    elif request.mimetype == "multipart/form-data":
        data_text = request.form.get("data")
        if data_text is None:
            abort(400)

        try:
            data = json.loads(data_text)
        except json.JSONDecodeError:
            abort(400)

        image = request.files.get("image")
    else:
        abort(415)

    return schema.load(data), image