import os
import unittest
from datetime import datetime, timedelta
from decimal import Decimal

os.environ.setdefault('DATABASE_URL', 'sqlite://')
from app import (app, db, User, Appointment, AppointmentService, Service,
                 Movimentacao, TipoMovimentacao, FormaPagamento, SALON_TIMEZONE)


class HomeTest(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        with app.app_context():
            self.assertIn(db.engine.url.database, (None, ':memory:', ''))
            db.drop_all()
            db.create_all()
            for id_, name, role in [(1, 'Dona', 'proprietario'), (2, 'Cliente Um', 'cliente'),
                                     (3, 'Profissional Um', 'profissional'), (4, 'Cliente Dois', 'cliente'),
                                     (5, 'Profissional Dois', 'profissional')]:
                db.session.add(User(id=id_, nome=name, email=f'{id_}@example.test', senha_hash='x', tipo=role))
            db.session.add(Service(id=1, nome='Corte', preco=Decimal('100'), duracao_minutos=30))
            db.session.flush()
            now = datetime.now(SALON_TIMEZONE)
            for id_, client, prof in [(1, 2, 3), (2, 4, 5)]:
                a = Appointment(id=id_, cliente_id=client, profissional_id=prof,
                                agendado_para=now + timedelta(minutes=1), status='aguardando')
                a.itens.append(AppointmentService(servico_id=1, profissional_id=prof, nome_servico='Corte', valor_cobrado=Decimal('100'), duracao_prevista_minutos=30))
                db.session.add(a)
            db.session.add(Movimentacao(tipo=TipoMovimentacao.ENTRADA, descricao='Teste', categoria='Serviço', forma_pagamento=FormaPagamento.PIX, valor_bruto=150, valor_liquido=150, data=now.replace(tzinfo=None)))
            db.session.commit()
        self.client = app.test_client()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def login(self, id_):
        with self.client.session_transaction() as session:
            session['_user_id'] = str(id_)
            session['_fresh'] = True

    def test_owner(self):
        self.login(1)
        html = self.client.get('/home').get_data(as_text=True)
        self.assertIn('R$ 150,00', html)
        self.assertIn('Cliente Um', html)
        self.assertIn('Cliente Dois', html)

    def test_professional_scope(self):
        self.login(3)
        html = self.client.get('/home').get_data(as_text=True)
        self.assertIn('Cliente Um', html)
        self.assertNotIn('Cliente Dois', html)
        self.assertNotIn('Receita bruta', html)

    def test_client_scope(self):
        self.login(2)
        html = self.client.get('/home').get_data(as_text=True)
        self.assertIn('Profissional Um', html)
        self.assertNotIn('Profissional Dois', html)
        self.assertNotIn('Receita bruta', html)
