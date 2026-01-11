# Simple API implementation using flask to handle HTTP requests



import flask
from flask import request, jsonify
import sqlite3

app = flask.Flask(__name__)
app.config["DEBUG"] = True

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

# Generic handlers
@app.route('/', methods=['GET'])
def home():
    return '''<h1>Hecate Database API </h1>
<p><b>A prototype API for querying the Hecate state database.</b></p>
<br>
<h2>Interface examples:</h2>
<p> <b>/api/v1/nets/all</b> : return structured metadata for all nets</p>
<p> <b>/api/v1/nets?src_net=128.3.28.0</b> : return structured metadata for source net, can also use <i>dest_net</i> alone or in conjunction with src_net.</p>
<br>
<p> <b>/api/v1/interfaces/all</b> : return structured metadata for all interfaces</p>
<br>
<p> <b>/api/v1/circuits/all</b> : return structured metadata for all circuits</p>

'''

@app.errorhandler(404)
def page_not_found(e):
    return "<h1>404</h1><p>The resource could not be found.</p>", 404

# Interfaces for dumping complete set of data types
@app.route('/api/v1/nets/all', methods=['GET'])
def api_net_all():
    conn = sqlite3.connect('hecate_data.db')
    conn.row_factory = dict_factory
    cur = conn.cursor()
    all_nets = cur.execute('SELECT * FROM flow_metadata;').fetchall()

    return jsonify(all_nets)

@app.route('/api/v1/interfaces/all', methods=['GET'])
def api_int_all():
    conn = sqlite3.connect('hecate_data.db')
    conn.row_factory = dict_factory
    cur = conn.cursor()
    all_ints = cur.execute('SELECT * FROM interface_metadata;').fetchall()

    return jsonify(all_ints)

@app.route('/api/v1/circuits/all', methods=['GET'])
def api_circuit_all():
    conn = sqlite3.connect('hecate_data.db')
    conn.row_factory = dict_factory
    cur = conn.cursor()
    all_circuits = cur.execute('SELECT * FROM circuit_metadata;').fetchall()

    return jsonify(all_circuits)

# Interfaces for specific value queries
@app.route('/api/v1/nets', methods=['GET'])
def api_net_filter():
    query_parameters = request.args

    src_net = query_parameters.get('src_net')
    dest_net = query_parameters.get('dest_net')
    #author = query_parameters.get('')

    query = "SELECT * FROM flow_metadata WHERE"
    to_filter = []

    if src_net:
        query += ' src_net=? AND'
        to_filter.append(src_net)
    if dest_net:
        query += ' dest_net=? AND'
        to_filter.append(dest_net)
    #if author:
    #    query += ' author=? AND'
    #    to_filter.append(author)
    if not (src_net or dest_net):
        return page_not_found(404)

    query = query[:-4] + ';'

    conn = sqlite3.connect('hecate_data.db')
    conn.row_factory = dict_factory
    cur = conn.cursor()

    results = cur.execute(query, to_filter).fetchall()

    return jsonify(results)

app.run()

