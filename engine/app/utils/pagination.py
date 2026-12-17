from flask import abort, request


def pagination_params():
    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))
    except ValueError:
        abort(400)

    if page < 1 or not 1 <= per_page <= 100:
        abort(400)

    return page, per_page


def page_to_dict(page, schema):
    return {
        "items": schema.dump(page.items, many=True),
        "page": page.page,
        "per_page": page.per_page,
        "total": page.total,
    }