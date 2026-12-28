from monitor import *
import unittest

class Check(unittest.TestCase):
    def test_filter(self):
        self.assertEqual(list(process([(1,30,60),(2,60,30)]))[-1][3:],(40,50))
    def test_input(self):
        for rows in [[],[(1,101,0)],[(1,2,3),(1,3,4)],[(1,float('nan'),1)]]:
            with self.assertRaises(ValueError):
                list(process(rows))
    def test_storage(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d).resolve()/'test.db'
            box=Fernet(Fernet.generate_key())
            rows=list(process([(1,20,40),(2,50,60)]))
            save(db,seal(box,rows,'file'))
            self.assertEqual(rows,read(db,box,'file'))
            with self.assertRaises(InvalidToken):
                read(db,Fernet(Fernet.generate_key()),'file')
            with self.assertRaises(ValueError):
                read(db,box,'live')
            with closing(sqlite3.connect(db)) as con,con:
                con.execute("UPDATE sample SET token=X'00'")
            with self.assertRaises(InvalidToken):
                read(db,box,'file')
if __name__=='__main__':
    unittest.main(verbosity=2)
