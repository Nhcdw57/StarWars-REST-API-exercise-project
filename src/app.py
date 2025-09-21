"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, Planets, People, Favorites
from sqlalchemy import select
# from models import Person

app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace(
        "postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)

# Mimics a session
# !!!!!!!!!===___(class is abandoned after having routes require user id in body)___===!!!!!!!!!!!!!!!!!

# class Session:
#     def __init__(self, user_id):
#         self.session_user_id = user_id

#     def change_user(self, user_id):
#         self.session_user_id = user_id
# session = Session(-1)


# Handles checking if the session's user exists and initializes it if not or "logs in" with that id if it does exist
# !!!!!!!!!===___(Function is abandoned after having routes require user id in body)___===!!!!!!!!!!!!!!!!!

# def handle_user_session(id=-1):
#     user = User.query.all()
#     id_check = User.query.get(id)
#     if id == -1 or id_check == None:
#         if len(user) == 0:
#             initialized_user = User(email = "intialized_email@initialized_gmail.com", password = "initialized_password")
#             db.session.add(initialized_user)
#             db.session.commit()
#             user = User.query.all()
#         session.session_user_id = user[0].id
#     else:
#         session.session_user_id = id_check.id
#     return session.session_user_id

def search_favorites_list(fav_type,fav_id,user_id):
    return db.session.execute(select(Favorites).
                              where(Favorites.target_type == fav_type, 
                                    Favorites.target_id == fav_id, 
                                    Favorites.user_id == user_id)
                                    ).scalar_one_or_none()

# Handle/serialize errors like a JSON object
@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code

# generate sitemap with all your endpoints


@app.route('/')
def sitemap():
    return generate_sitemap(app)


@app.route('/user', methods=['GET'])
def handle_hello():
    response_body = {
        "msg": "Hello, this is your GET /user response "
    }
    return jsonify(response_body), 200


@app.route('/users', methods=['GET'])
def get_all_users_route():
    response_body = User.query.all()
    if len(response_body) == 0:
        return "There's no users in the database.", 200
    response_body = list(map(lambda x: x.serialize(), response_body))

    return jsonify(response_body), 200


@app.route('/user/<int:user_id>/favorites', methods=['GET'])
def get_user_favorites_route(user_id):
    # user_id = handle_user_session(session.session_user_id)

    # request_data = request.json
    # if not "user_id" in request_data:
    #     return "Error: invalid request body, body does not contain the user id within the key: 'user_id'", 400

    # user_id = request_data["user_id"]
    user = User.query.get(user_id)
    if user == None:
        return f"Error, no user with the id of {user_id} exists in the database", 400

    response_body = list(map(lambda fav: fav.serialize(), user.favorites_list))
    return jsonify(response_body), 200


@app.route('/favorite/planet/<int:planet_id>', methods=['POST'])
def post_user_favorite_planet_route(planet_id):
    # favoriting_user_id = handle_user_session(session.session_user_id)
    request_data = request.json
    if not "user_id" in request_data:
        return "Error: invalid request body, body does not contain the user id within the key: 'user_id'", 400

    favoriting_user_id = request_data["user_id"]
    favoriting_user = User.query.get(favoriting_user_id)
    if favoriting_user == None:
        return f"Error, no user with the id of {favoriting_user_id} exists in the database", 400

    new_favorite_target = db.session.get(Planets, planet_id)
    if new_favorite_target == None:
        return f"Error, no planet with the id of {planet_id} can be added to the favorites", 400
    duplicate_check = search_favorites_list("planets",planet_id,favoriting_user_id)
    if duplicate_check:
        return f"Already added {new_favorite_target.name} to the favorites list, aborting", 400

    new_favorite = Favorites(target_type="planets", 
                             target_id=planet_id,
                             target_name=new_favorite_target.name, 
                             user_id=favoriting_user_id, 
                             user=favoriting_user)
    new_favorite = new_favorite
    db.session.add(new_favorite)
    db.session.commit()

    return f"Added {new_favorite_target.name} to the favorites list", 200


@app.route('/favorite/people/<int:person_id>', methods=['POST'])
def post_user_favorite_people_route(person_id):
    # favoriting_user_id = handle_user_session(session.session_user_id)
    request_data = request.json
    if not "user_id" in request_data:
        return "Error: invalid request body, body does not contain the user id within the key: 'user_id'", 400

    favoriting_user_id = request_data["user_id"]
    favoriting_user = User.query.get(favoriting_user_id)
    if favoriting_user == None:
        return f"Error, no user with the id of {favoriting_user_id} exists in the database", 400

    new_favorite_target = db.session.get(People, person_id)
    if new_favorite_target == None:
        return f"Error, no person with the id of {person_id} can be added to the favorites", 400
    duplicate_check = search_favorites_list("people",person_id,favoriting_user_id)
    if duplicate_check:
        return f"Already added {new_favorite_target.name} to the favorites list, aborting", 400

    new_favorite = Favorites(target_type="peoples", target_id=person_id,
                             target_name=new_favorite_target.name, user_id=favoriting_user_id, user=favoriting_user)
    db.session.add(new_favorite)
    db.session.commit()

    return f"Added {new_favorite_target.name} to the favorites list", 200


@app.route('/people', methods=['GET'])
def get_all_people_route():
    response_body = People.query.all()
    if len(response_body) == 0:
        return "There's no people in the database.", 200
    response_body = list(map(lambda x: x.serialize(), response_body))
    return jsonify(response_body), 200


@app.route('/planets', methods=['GET'])
def get_all_planets_route():
    response_body = Planets.query.all()
    if len(response_body) == 0:
        return "There's no planets in the database.", 200
    response_body = list(map(lambda x: x.serialize(), response_body))
    return jsonify(response_body), 200


@app.route('/people/<int:person_id>', methods=['GET'])
def get_one_person_route(person_id):
    response_body = People.query.get(person_id)
    if response_body == None:
        return f"Error, person with id of {person_id} not found", 400
    response_body = response_body.serialize()
    return jsonify(response_body), 200


@app.route('/planets/<int:planet_id>', methods=['GET'])
def get_one_planet_route(planet_id):
    response_body = Planets.query.get(planet_id)
    if response_body == None:
        return f"Error, planet with id of {planet_id} not found", 400
    response_body = response_body.serialize()
    return jsonify(response_body), 200


@app.route('/favorite/people/<int:person_id>/<int:user_id>', methods=['DELETE'])
def delete_user_favorite_people_route(person_id, user_id):

    delete_target = search_favorites_list("people",person_id,user_id)
    if delete_target == None:
        return f"Error, no person with the id of {person_id} can be removed from the favorites", 400

    db.session.delete(delete_target)
    db.session.commit()

    return f"Deleted {delete_target.target_name} from the favorites list", 200


@app.route('/favorite/planets/<int:planet_id>/<int:user_id>', methods=['DELETE'])
def delete_user_favorite_planet_route(planet_id, user_id):

    delete_target = search_favorites_list("planets",planet_id,user_id)
    if delete_target == None:
        return f"Error, no planet with the id of {planet_id} can be removed from the favorites", 400

    db.session.delete(delete_target)
    db.session.commit()

    return f"Deleted {delete_target.target_name} from the favorites list", 200

# i need to remove a user to fix a mistake in the database, making a route to delete user


@app.route('/delete_this_now/<int:user_id>', methods=['DELETE'])
def delete_user_route(user_id):
    delete_target = db.session.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if delete_target == None:
        return f"Error, no User with the id of {user_id} can be deleted", 400

    db.session.delete(delete_target)
    db.session.commit()

    return f"Annihalated the user {delete_target.email} from the database ", 200


# this only runs if `$ python src/app.py` is executed
if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)
