from app import query
from datetime import date,timedelta
if not query('SELECT id FROM transactions',fetch=True):
    for title,kind,category,amount,days in [('Salary','Income','Salary',25000,10),('Groceries','Expense','Food',1800,7),('Bus pass','Expense','Transport',900,5),('Books','Expense','Education',1200,3),('Coffee','Expense','Food',150,0)]:
        query('INSERT INTO transactions(title,kind,category,amount,day) VALUES(?,?,?,?,?)',(title,kind,category,amount,(date.today()-timedelta(days=days)).isoformat()))
    print('Demo transactions added.')
