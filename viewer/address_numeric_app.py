"""NTG1 Explorer with bounded address queries; frozen base viewer stays intact.

Run from the repository: python3 viewer/address_numeric_app.py
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))  # repo root -> ntg1
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # sibling app.py

import os
from flask import jsonify, render_template, request
import app as viewer
from ntg1.address_service_numeric import DiscAddressReader
from ntg1.core import InvalidError

app = viewer.app


def address_index():
    html = render_template('index.html')
    html = html.replace('</head>', '<link rel="stylesheet" href="/static/address-query.css">\n</head>')
    return html.replace('</body>', '<script src="/static/address-query.js"></script>\n</body>')


def address_position(item_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error='Expected an address query object'), 400
    streets, number = body.get('streetIDs'), body.get('number')
    if (not isinstance(streets, list) or len(streets) > 256
            or any(type(v) is not int or not 0 <= v <= 65535 for v in streets)
            or type(number) is not int or not -0x80000000 <= number <= 0x7fffffff):
        return jsonify(error='Use up to 256 logical street IDs and a signed 32-bit house number'), 400
    with viewer.STATE_LOCK:
        if viewer.STATE['busy']:
            return jsonify(error='Wait for the image to finish opening'), 409
        disc = viewer.STATE['disc']
        item = viewer.STATE['items_by_id'].get(item_id)
        if disc is None or item is None:
            return jsonify(error='No such item'), 404
        if body.get('discPath') != disc.path:
            return jsonify(error='The opened image changed; select the member again'), 409
        cached = viewer.STATE.get('address_reader')
        reader = cached[2] if cached and cached[0] is disc and cached[1] == item_id else None
    try:
        if reader is None:
            reader = DiscAddressReader(disc, item)
        result = reader.lookup(streets, number)
    except InvalidError as error:
        return jsonify(error=str(error), unsupported=True), 422
    with viewer.STATE_LOCK:
        if viewer.STATE['disc'] is not disc or viewer.STATE['busy']:
            return jsonify(error='The opened image changed; retry the lookup'), 409
        # One cached reader, tied to the actual Disc object, keeps retention bounded.
        viewer.STATE['address_reader'] = (disc, item_id, reader)
    return jsonify(result)


def install():
    """Activate this variant's views on the shared viewer app.

    address_app and address_numeric_app extend the same base app; only one is
    active per process. Re-installing swaps the view functions instead of
    registering the endpoint twice (which Flask rejects).
    """
    app.view_functions['index'] = address_index
    if 'address_position' in app.view_functions:
        app.view_functions['address_position'] = address_position
    else:
        app.add_url_rule('/api/item/<path:item_id>/address-position', 'address_position',
                         address_position, methods=['POST'])


install()


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', '5061')), debug=False, threaded=True)
