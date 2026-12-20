"""Run as a standalone script with python test_progress_smoke.py."""
if __name__ == '__main__':
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(WILD_WITHIN_DB=tmp+'/test.db', DATABASE_URL='', GROWTH_OWNER_ID='1', COOKIE_SECURE='0')
        from app import app, connect
        app.testing = True
        c = app.test_client()
        with connect() as db:
            for i in range(1,4):
                db.execute("INSERT INTO users(id,display_name,email,password_hash,created_at) VALUES(?,?,?,?,?)",
                           (i,'Person',str(i)+'@example.org','x','2026'))
            assert db.execute('SELECT COUNT(*) FROM growth_library').fetchone()[0] == 30

        def login(uid):
            with c.session_transaction() as s:
                s.update(user_id=uid, csrf_token='abc')

        def post(action, code=303, **data):
            r=c.post('/progress', data=dict(action=action,csrf_token='abc',**data))
            assert r.status_code==code, r.status_code

        def page():
            return c.get('/progress').get_data(as_text=True)

        assert c.get('/progress').status_code==302
        login(2)
        assert c.post('/progress').status_code==400
        for p in 'Fitness Knowledge Pleasure Exploration Fashion Adaptability'.split():
            assert c.get('/progress?path='+p).status_code==200
        assert c.get('/').status_code==200
        post('check',step=0)
        assert 'Undo Set a goal' in page()
        post('undo',step=0)
        assert 'Undo Set a goal' not in page()
        post('note',note='secret reflection')
        post('ask',question='private question')
        assert 'secret reflection' in page()
        login(3)
        assert 'secret reflection' not in page() and 'private question' not in page()
        post('answer',403)
        post('host',403)
        login(1)
        assert 'private question' in page() and 'secret reflection' not in page()
        with connect() as db:
            q=db.execute('SELECT id FROM growth_questions').fetchone()[0]
        post('answer',id=q,answer='personal reply')
        post('host',title='Walk',starts='2099-10-10T14:00',venue='Park')
        with connect() as db:
            e=db.execute('SELECT id FROM growth_events').fetchone()[0]
        login(2)
        assert 'personal reply' in page()
        post('join',id=e)
        post('join',id=e)
        assert '1 attending' in page()
        post('leave',id=e)
        assert '0 attending' in page()
        post('cancel',403,id=e)
        login(1)
        post('cancel',id=e)
        assert 'No meetups' in page()
        print('Passed')
