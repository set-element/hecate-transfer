import csv
import json 
import sys

import sqlite3
from sqlite3 import Error

import arrow
# Documenting this here: the dictionary index entries look like ' Description'
#    which is messed up cause of the extra space. This has eaten hours of my
#    life before so beware.

# The text file is taken from https://esdb.es.net/circuits and exported as a CSV, 
#   currently filtering on 6.2 as well.

def time_convert(human_time):
    """
    Take human readable time from command line and return unix time equiv
    :param human_time: format 2022-02-09T00:00:00Z
    :return: ISO 8601 format date/time string
    """ 
    return_time = "YYYY-MM-DDTHH:MM:SS-04"

    try:
        arrow_time = arrow.get(human_time)
    except arrow.parser.ParserError as e:
        logging.error(e)
        return return_time

    # round to minute value and convert to string
    return_time = arrow_time.floor('minute').format()
    return return_time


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
        logging.error(e)

    return conn


def insert_record(conn, record):
    """
    Create a new entry into the flow_metadata table. Will overwrite table value.
    :param conn: database conn
    :param record: database table record
    :return: lastrowid
    """
    #print("INSERTING: ", flow_md)
    sql = ''' INSERT INTO circuits(CircuitID,Provider,ProvdierCircuitID,Description,Type,State,EndpointA,EndpointZ)
              VALUES(?,?,?,?,?,?,?,?) '''

    cur = conn.cursor()
    cur.execute(sql, record)
    conn.commit()
    return cur.lastrowid


conn_write = create_connection("circuit_data.db")

with open('esdb-circuit-list.csv') as csvfile:
    circuit = csv.DictReader(csvfile)
    
    for row in circuit:
        print(row)
        record = list()
        record.append(row['Circuit ID'])
        record.append(row[' Provider'])
        record.append(row[' Provider Circuit ID'])
        record.append(row[' Description'])
        record.append(row[' Type'])
        record.append(row[' State'])
        record.append(row[' Endpoint A'])
        record.append(row[' Endpoint Z'])
       
        insert_record(conn_write,record) 
        
        
        
        
        
        