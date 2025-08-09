from flask import Flask, request, jsonify
from config import Config
from extensions import db, jwt
from flask_jwt_extended import (
    JWTManager, jwt_required, create_access_token,
    get_jwt_identity
)

from models import Ad, User


app = Flask('ads')
app.config.from_object(Config)
db.init_app(app)
jwt.init_app(app)


@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or not all(i in data for i in ['email', 'password']):
        return jsonify({'error': 'Заполните все поля!'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Пользователь с таким email уже существует!'}), 400
    
    user = User(email=data['email'])
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    
    return jsonify({'message': 'Пользователь успешно зарегистрирован!'}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data['email']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Данные неверны.'}), 401
    
    access_token = create_access_token(identity=str(user.id))
    return jsonify({'access_token': access_token}), 200

@app.route('/ads', methods=['POST'])
@jwt_required()
def create_ad():
    data = request.get_json()
    if not data or not all(i in data for i in ['title', 'description']):
        return jsonify({'error': 'Заполните все поля!'}), 400
    
    current_user_id = get_jwt_identity()
    ad = Ad(
        title=data['title'],
        description=data['description'],
        owner_id=current_user_id
    )
    
    db.session.add(ad)
    db.session.commit()
    return jsonify(ad.to_dict()), 201
    
@app.route('/ads/<int:ad_id>', methods=['GET'])
def get_ad(ad_id):
    ad = Ad.query.get(ad_id)
    if not ad:
        return jsonify({'error': 'Объявление не найдено'}), 404
    return jsonify(ad.to_dict())

@app.route('/ads/<int:ad_id>', methods=['DELETE'])
@jwt_required()
def delete_ad(ad_id):
    ad = Ad.query.get(ad_id)
    if not ad:
        return jsonify({'error': 'Объявление не найдено'}), 404
    
    current_user_id = get_jwt_identity()
    if current_user_id != ad.owner_id:
        return jsonify({'error', 'Вы не можете удалить данное объявление, поскольку не являетсь его владельцем.'}), 403
    
    db.session.delete(ad)
    db.session.commit()
    return jsonify({'message': 'Объявление удалено!'}), 200


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)