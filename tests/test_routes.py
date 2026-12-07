import os
import sys
import unittest

import json

# Add parent directory to path for import
sys.path.append(os.path.join(os.path.dirname(os.path.realpath(__file__)), os.pardir))

from app import app, db
from app.models import Menu

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
TEST_DB = os.path.join(BASE_DIR, 'test.db')


class BasicTests(unittest.TestCase):

    def setUp(self):
        app.config['SQLALCHEMY_DATABASE_URI'] = \
            os.environ.get('TEST_DATABASE_URL') or \
            'sqlite:///' + TEST_DB
        self.app = app.test_client()
        db.drop_all()
        db.create_all()

    def tearDown(self):
        pass

    def test_home(self):
        response = self.app.get('/', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'application/json')
        body = json.loads(response.data)
        self.assertEqual(body['status'], 'ok')

    def test_menu_empty(self):
        response = self.app.get('/menu', follow_redirects=True)
        self.assertEqual(response.status_code, 404)

    def test_menu_item(self):
        test_name = "test"
        test_item = Menu(name=test_name)
        db.session.add(test_item)
        db.session.commit()
        response = self.app.get('/menu', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'application/json')
        body = json.loads(response.data)
        self.assertTrue('today_special' in body)
        self.assertEqual(body['today_special'], test_name)

    def test_menu_empty_explains_why(self):
        response = self.app.get('/menu')
        self.assertEqual(response.mimetype, 'application/json')
        body = json.loads(response.data)
        self.assertEqual(body, {'error': 'Sorry, the service is not available today.'})

    def test_menu_returns_only_the_first_item(self):
        db.session.add(Menu(name='soup'))
        db.session.commit()
        db.session.add(Menu(name='salad'))
        db.session.commit()
        response = self.app.get('/menu')
        self.assertEqual(json.loads(response.data), {'today_special': 'soup'})

    def test_menu_keeps_non_ascii_names(self):
        db.session.add(Menu(name='Crème brûlée'))
        db.session.commit()
        response = self.app.get('/menu')
        self.assertEqual(json.loads(response.data)['today_special'], 'Crème brûlée')

    def post_menu(self, payload):
        return self.app.post('/menu', data=json.dumps(payload),
                             content_type='application/json')

    def test_add_menu_item(self):
        response = self.post_menu({'name': 'Lasagne'})
        self.assertEqual(response.status_code, 201)
        body = json.loads(response.data)
        self.assertEqual(body['name'], 'Lasagne')
        self.assertEqual(Menu.query.get(body['id']).name, 'Lasagne')

    def test_added_item_is_shown_on_menu(self):
        self.post_menu({'name': 'Lasagne'})
        response = self.app.get('/menu')
        self.assertEqual(json.loads(response.data), {'today_special': 'Lasagne'})

    def test_add_menu_item_trims_spaces(self):
        response = self.post_menu({'name': '  Lasagne  '})
        self.assertEqual(json.loads(response.data)['name'], 'Lasagne')

    def test_add_menu_item_rejects_invalid_names(self):
        payloads = ({}, {'name': ''}, {'name': '   '}, {'name': None},
                    {'name': 5}, ['Lasagne'], {'name': 'x' * 65})
        for payload in payloads:
            response = self.post_menu(payload)
            self.assertEqual(response.status_code, 400, payload)
            self.assertTrue('error' in json.loads(response.data), payload)
        self.assertEqual(Menu.query.count(), 0)

    def test_add_menu_item_accepts_longest_name(self):
        self.assertEqual(self.post_menu({'name': 'x' * 64}).status_code, 201)

    def test_add_menu_item_rejects_non_json(self):
        response = self.app.post('/menu', data='name=Lasagne',
                                 content_type='text/plain')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Menu.query.count(), 0)

    def test_unsupported_methods_are_rejected(self):
        self.assertEqual(self.app.post('/').status_code, 405)
        self.assertEqual(self.app.delete('/menu').status_code, 405)

    def test_unknown_route_returns_404(self):
        response = self.app.get('/does-not-exist')
        self.assertEqual(response.status_code, 404)

if __name__ == "__main__":
    unittest.main()
