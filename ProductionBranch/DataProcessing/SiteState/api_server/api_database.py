import flask
from flask import request, jsonify,  url_for, redirect, render_template, Response, json
import sqlite3
from sqlite3 import Error
import logging
from configparser import ConfigParser

import io
import csv
#

## Configuration Data
cfg = ConfigParser()
cfg.read('api_database.cfg')

# logging setup and config
logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.DEBUG)
#logging.basicConfig(format='%(asctime)s - %(message)s', datefmt='%d-%b-%y %H:%M:%S',level=logging.INFO)
#
# Database config
CLUSTER_OUTPUT_DIR=cfg.get('database','CLUSTER_OUTPUT_DIR')
CLUSTER_OUTPUT_DATABASE=cfg.get('database','CLUSTER_OUTPUT_DATABASE')
CLUSTER_DATATABLE=cfg.get('database','CLUSTER_DATATABLE')

## - - - - - - - - - - - ##
app = flask.Flask(__name__)
app.config["DEBUG"] = True

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

## - - - - - - - - - - - ##
# General handlers
@app.errorhandler(404)
def page_not_found(e):
    return "<h1>404</h1><p>The resource could not be found.</p>", 404

@app.route('/', methods=['GET'])
def home():
    return render_template('index.html')

# API::NET handlers
@app.route('/api/v1/nets/all', methods=['GET'])
def api_all():
    conn = sqlite3.connect(CLUSTER_OUTPUT_DIR + "/" + CLUSTER_OUTPUT_DATABASE)
    conn.row_factory = dict_factory
    cur = conn.cursor()
    exec_sql = "SELECT * FROM " + CLUSTER_DATATABLE + ";"
    results = cur.execute(exec_sql).fetchall()

    return Response(json.dumps(results), mimetype='application/json')

# filter on src_net, dest_net and site 
@app.route('/api/v1/nets', methods=['GET'])
def api_nets():
    query_parameters = request.args

    src_net = query_parameters.get('src_net')
    dest_net = query_parameters.get('dest_net')
    site = query_parameters.get('site')

    query = "SELECT * FROM flow_metadata WHERE"
    to_filter = []

    if src_net:
        query += ' src_net=? AND'
        to_filter.append(src_net)
    if dest_net:
        query += ' dest_net=? AND'
        print(dest_net)
        to_filter.append( str(dest_net) )
    if site:
        query += ' site=?'
        to_filter.append(site)
    
    if not (src_net or dest_net or site):
        return page_not_found(404)

    query = query + ';'
    conn = sqlite3.connect(CLUSTER_OUTPUT_DIR + "/" + CLUSTER_OUTPUT_DATABASE)
    conn.row_factory = dict_factory
    cur = conn.cursor()
    results = cur.execute(query, to_filter).fetchall()

    return Response(json.dumps(results), mimetype='application/json')

# filter on src_net, dest_net and site 
@app.route('/api/v1/site', methods=['GET'])
def api_site():
    query_parameters = request.args

    site = query_parameters.get('site')

    if not (site):
        return page_not_found(404)

    query = "SELECT * FROM flow_metadata WHERE"
    to_filter = []

    if site:
        query += ' site=?'
        to_filter.append(site)
    
    query = query + ';'
    conn = sqlite3.connect(CLUSTER_OUTPUT_DIR + "/" + CLUSTER_OUTPUT_DATABASE)
    conn.row_factory = dict_factory
    cur = conn.cursor()
    results = cur.execute(query, to_filter).fetchall()

    return Response(json.dumps(results), mimetype='application/json')


# filter on site record insert time
@app.route('/api/v1/site_time', methods=['GET'])
def api_site_time():
    query_parameters = request.args

    start_time = query_parameters.get('start_time')
    end_time = query_parameters.get('end_time')
    site = query_parameters.get('site')

    query = "SELECT * FROM flow_metadata WHERE"
    to_filter = []

    if start_time:
        query += ' insert_date>? AND'
        to_filter.append(start_time)
    if end_time:
        query += ' insert_date<? AND'
        to_filter.append(end_time)
    if site:
        query += ' site=?'
        to_filter.append(site)
    
    if not (start_time or end_time or site):
        return page_not_found(404)

    query = query + ';'

    conn = sqlite3.connect(CLUSTER_OUTPUT_DIR + "/" + CLUSTER_OUTPUT_DATABASE)
    conn.row_factory = dict_factory
    cur = conn.cursor()
    results = cur.execute(query, to_filter).fetchall()

    return Response(json.dumps(results), mimetype='application/json')

app.run()

