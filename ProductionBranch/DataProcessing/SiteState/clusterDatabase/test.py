
import sqlite3
from sqlite3 import Error

DATABASE="hecate_data.db"

def create_connection(db_file):
    """ create a database connection to the SQLite database
        specified by the db_file
    :param db_file: database file
    :return: Connection object or None
    """
    conn = None
    try:
        conn = sqlite3.connect(db_file)
    except Error as e:
        print(e)

    return conn

def select_all_tasks(conn):
    """
    Query all rows in the tasks table
    :param conn: the Connection object
    :return:
    """
    cur = conn.cursor()
    cur.execute("SELECT * FROM flow_metadata")

    # rows is a list()
    rows = cur.fetchall()
    print("Object type: ", type(rows))
    for row in rows:
        print(row)
        for item in row:
            print(type(item),":",item)	



conn = create_connection(DATABASE)
select_all_tasks(conn)

