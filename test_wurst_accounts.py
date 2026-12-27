"""Account policy tests using an isolated temporary database."""
import os
import tempfile
import unittest
with tempfile.TemporaryDirectory() as _bootstrap:
    os.environ.setdefault('COAST_ACCOUNT_DB',os.path.join(_bootstrap,'accounts.sqlite3'))
    import coast_accounts as a

class AccountTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.old_db=a.DB
        a.DB=os.path.join(self.temp.name,'accounts.sqlite3')
        a.init()
        a.SESSIONS.clear()
        a.ATTEMPTS.clear()
    def tearDown(self):
        a.SESSIONS.clear()
        a.ATTEMPTS.clear()
        a.DB=self.old_db
        self.temp.cleanup()
    def test_password_policy(self):
        for pw in ('Abc!defg','Äbc!defg','Abc€defg'):
            self.assertTrue(a.valid_new_password(pw))
        for pw in ('abc!defg','ABC!DEFG','Abcdef12','Ab!cdef','Abc defg','Ab!'+('x'*126)):
            self.assertFalse(a.valid_new_password(pw))
            self.assertEqual(a.process('register',{'name':'player','password':pw},'test')[0],400)
    def test_registration_login(self):
        creds={'name':'Player_1','password':'Abc!defg'}
        status,result=a.process('register',creds,'test')
        self.assertEqual(status,200)
        self.assertEqual(a.identity(result['account_token']),'player_1')
        with a.db() as c:
            user=c.execute('SELECT password,salt FROM users').fetchone()
            self.assertNotEqual(user['password'],creds['password'])
        self.assertEqual(a.process('register',creds,'test')[0],409)
        self.assertEqual(a.process('login',dict(creds,password='Wrong!12'),'test')[0],403)
        status,result=a.process('login',creds,'test')
        self.assertEqual(status,200)
        self.assertEqual(a.process('logout',{'account_token':result['account_token']},'test')[0],200)
        self.assertIsNone(a.identity(result['account_token']))
if __name__=='__main__':
    unittest.main()
