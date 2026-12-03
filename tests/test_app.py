import os,tempfile,unittest
folder=tempfile.TemporaryDirectory()
os.environ['SQLITE_PATH']=os.path.join(folder.name,'test.db')
from app import app,query
class TestApp(unittest.TestCase):
    def setUp(self):
        query('DELETE FROM transactions'); self.client=app.test_client()
    def test_health(self): self.assertEqual(self.client.get('/health').json,{'status':'ok'})
    def test_crud(self):
        data=dict(title='Lunch',kind='Expense',category='Food',amount='100',day='2026-12-02')
        self.client.post('/save',data=data); row=query('SELECT * FROM transactions',fetch=True)[0]
        self.assertIn(b'Lunch',self.client.get('/?month=all').data)
        self.client.post('/save',data=dict(data,id=row['id'],amount='200'))
        self.assertEqual(float(query('SELECT * FROM transactions',fetch=True)[0]['amount']),200)
        self.client.post('/delete/'+str(row['id'])); self.assertEqual(query('SELECT * FROM transactions',fetch=True),[])
    def test_invalid(self):
        self.client.post('/save',data=dict(title='Bad',kind='Expense',category='Food',amount='-1',day='2026-12-02'))
        self.assertEqual(query('SELECT * FROM transactions',fetch=True),[])
