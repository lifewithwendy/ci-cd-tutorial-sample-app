from flask import json, jsonify, request
from app import app
from app import db
from app.models import Menu

@app.route('/')
def home():
	return jsonify({ "status": "ok cool!", "version": "4" })

@app.route('/menu')
def menu():
    today = Menu.query.first()
    if today:
        body = { "today_special": today.name }
        status = 200
    else:
        body = { "error": "Sorry, the service is not available today." }
        status = 404
    return jsonify(body), status

@app.route('/menu', methods=['POST'])
def add_menu_item():
    data = request.get_json(silent=True)
    name = data.get('name') if isinstance(data, dict) else None
    if not isinstance(name, str) or not name.strip():
        return jsonify({ "error": "A non-empty 'name' is required." }), 400

    name = name.strip()
    max_length = Menu.name.type.length
    if len(name) > max_length:
        error = "'name' must be at most {} characters.".format(max_length)
        return jsonify({ "error": error }), 400

    item = Menu(name=name)
    db.session.add(item)
    db.session.commit()
    return jsonify({ "id": item.id, "name": item.name }), 201