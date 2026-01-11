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


@app.route('/', methods=['GET'])
def home():
    return '''<h1>Hecate Database API </h1>
<p>A prototype API for querying the Hecate state database.</p>'''

@app.route('/api/v1/nets/all', methods=['GET'])
def api_all():
    conn = sqlite3.connect('hecate_data.db')
    conn.row_factory = dict_factory
    cur = conn.cursor()
    all_books = cur.execute('SELECT * FROM flow_metadata;').fetchall()

    return jsonify(all_books)



@app.errorhandler(404)
def page_not_found(e):
    return "<h1>404</h1><p>The resource could not be found.</p>", 404


@app.route('/api/v1/nets', methods=['GET'])
def api_filter():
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

