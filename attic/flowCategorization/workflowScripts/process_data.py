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
    except Error as e:
        print(e)

    return conn



def search_flowmd(conn, src_net, dest_net):
    """
    Look for a flow value in the jumbo_flow table and return resullts
    :param conn:
    :param flow_md:
    :return: results
    """
    print("Searching for: ", src_net, dest_net,type(src_net))
    cur = conn.cursor()
    cur.execute("SELECT * from jumbo_flow WHERE src_net=? AND dest_net=?", (src_net,dest_net,))
    print("next")
    rows = cur.fetchall()

    return rows


def delete_flowmd(conn, src_net, dest_net):
    """
    Look for a flow value in the jumbo_flow table and return resullts
    :param conn:
    :param flow_md:
    :return: results
    """
    cur = conn.cursor()
    cur.execute("DELETE FROM jumbo_flow WHERE src_net=? AND dest_net=?",(src_net,dest_net,))


def insert_flowmd(conn, flow_md):
    """
    Create a new entry into the jumbo_flow table. Will overwrite table value.
    :param conn:
    :param flow_md:
    :return: values
    """
    sql = ''' INSERT INTO jumbo_flow(src_net,dest_net,weight,stale_date)
              VALUES(?,?,?,?) '''

    cur = conn.cursor()
    cur.execute(sql, flow_md)
    conn.commit()
    return cur.lastrowid

def update_flowmd(conn, flow_md):
    """
    Update a table entry - if not there insert as new. If insert_date is
        < stale_date, mod the weight, update and return.
    :param conn:
    :param flow_md:
    :return: True/False re change
    """ 

    src = flow_md[0]
    dest = flow_md[1]
    ret_val = False

    rows = search_flowmd(conn, src, dest)

    # if returned value is empty just insert the value since 
    #  it doesn't exist
    if ( len(rows) < 1 ):
        insert_flowmd(conn, flow_md)
        ret_val = True
    else:
        prev_rec_time = rows[0][3]
        current_rec_time = flow_md[3]

        if ( current_rec_time > prev_rec_time ):
            # update weight
            new_weight = flow_md[2] + rows[0][2]
            delete_flowmd(conn, src, dest)
            insert_flowmd(conn, (src, dest, new_weight, current_rec_time) )
            ret_val = True

    return ret_val


def main():
    database = r"jumbo_flow.db"

    # create dB connection
    conn = create_connection(database)

    with conn:

        flow_md = ( '10.0.0.1','20.0.0.2',5,'2020-11-22' )
        flow_md2 = ( '10.0.0.1','20.0.0.2',5,'2020-11-23' )
        insert_flowmd(conn,flow_md)
        update_flowmd(conn,flow_md2)

if __name__ == '__main__':
    main()
    
