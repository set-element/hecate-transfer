import sqlite3
from sqlite3 import Error


def create_connection(db_file):
    """ create a database connection to the SQLite database
        specified by db_file
    :param db_file: database file
    :return: Connection object or None
    """
    conn = None
    try:
        conn = sqlite3.connect(db_file)
        return conn
    except Error as e:
        print(e)

    return conn

def create_table(conn, create_table_sql):
    """ create a table from the create_table_sql statement
    :param conn: Connection object
    :param create_table_sql: a CREATE TABLE statement
    :return:
    """
    try:
        c = conn.cursor()
        c.execute(create_table_sql)
    except Error as e:
        print(e)


if __name__ == '__main__':

    jumbo_flow_table = """CREATE TABLE IF NOT EXISTS flow_metadata (
                              src_net text,
                              dest_net text,
                              type1 count,
                              weight1 count,
                              type2 count,
                              weight2 count,
                              update_date text
                           ); """	

    conn = create_connection(r"hecate_data.db")
    if conn is not None:
        create_table(conn, jumbo_flow_table)

    else:
        print("ERROR, dB connection failure")
