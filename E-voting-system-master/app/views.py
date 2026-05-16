import pymysql

connection = pymysql.connect(
    host='localhost',
    user='evotinguser',
    password='evoting123',
    database='evoting'
)

cursor = connection.cursor()

import datetime
import json

import requests

from flask import (
    render_template,
    redirect,
    request,
    flash,
    session
)

from app import app


# Blockchain node
CONNECTED_SERVICE_ADDRESS = "http://127.0.0.1:8000"

POLITICAL_PARTIES = [
    "Democratic Party",
    "Republican Party",
    "Socialist party"
]

posts = []


# Fetch voter IDs
def get_voter_ids():

    query = "SELECT voter_id FROM users"

    cursor.execute(query)

    result = cursor.fetchall()

    voter_ids = []

    for row in result:
        voter_ids.append(row[0])

    return voter_ids


# Fetch blockchain data
def fetch_posts():

    get_chain_address = "{}/chain".format(
        CONNECTED_SERVICE_ADDRESS
    )

    response = requests.get(get_chain_address)

    if response.status_code == 200:

        content = []

        chain = json.loads(response.content)

        for block in chain["chain"]:

            for tx in block["transactions"]:

                tx["index"] = block["index"]

                tx["hash"] = block["previous_hash"]

                content.append(tx)

        global posts

        posts = sorted(
            content,
            key=lambda k: k['timestamp'],
            reverse=True
        )


# HOME PAGE
@app.route('/')
def index():

    # Protected route
    if 'user' not in session:

        return redirect('/login')

    fetch_posts()

    vote_gain = []

    for post in posts:
        vote_gain.append(post["party"])

    return render_template(
        'index.html',
        title='E-voting system using Blockchain and Python',
        posts=posts,
        vote_gain=vote_gain,
        node_address=CONNECTED_SERVICE_ADDRESS,
        readable_time=timestamp_to_string,
        political_parties=POLITICAL_PARTIES,
        voter_ids=get_voter_ids()
    )


# VOTING
@app.route('/submit', methods=['POST'])
def submit_textarea():

    # Protected voting
    if 'user' not in session:

        return redirect('/login')

    party = request.form["party"]

    voter_id = request.form["voter_id"]

    post_object = {
        'voter_id': voter_id,
        'party': party,
    }

    # Check voter exists
    query = """
    SELECT * FROM users
    WHERE voter_id=%s
    """

    cursor.execute(query, (voter_id))

    user = cursor.fetchone()

    if not user:

        flash('Invalid Voter ID!', 'error')

        return redirect('/')

    # Check already voted
    query = """
    SELECT has_voted
    FROM users
    WHERE voter_id=%s
    """

    cursor.execute(query, (voter_id))

    result = cursor.fetchone()

    if result[0]:

        flash('You already voted!', 'error')

        return redirect('/')

    # Blockchain transaction
    new_tx_address = "{}/new_transaction".format(
        CONNECTED_SERVICE_ADDRESS
    )

    requests.post(
        new_tx_address,
        json=post_object,
        headers={'Content-type': 'application/json'}
    )

    # Update vote status
    update_query = """
    UPDATE users
    SET has_voted=TRUE
    WHERE voter_id=%s
    """

    cursor.execute(update_query, (voter_id))

    connection.commit()

    flash('Vote submitted successfully!', 'success')

    return redirect('/')


# REGISTRATION
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']

        email = request.form['email']

        password = request.form['password']

        voter_id = request.form['voter_id']

        query = """
        INSERT INTO users
        (name,email,password,voter_id)

        VALUES(%s,%s,%s,%s)
        """

        cursor.execute(
            query,
            (name, email, password, voter_id)
        )

        connection.commit()

        flash(
            'Registration Successful!',
            'success'
        )

        return redirect('/login')

    return render_template('register.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']

        password = request.form['password']

        query = """
        SELECT * FROM users
        WHERE email=%s AND password=%s
        """

        cursor.execute(query, (email, password))

        user = cursor.fetchone()

        if user:

            session['user'] = email

            flash('Login Successful!', 'success')

            return redirect('/')

        else:

            flash('Invalid Email or Password!', 'error')

            return redirect('/login')

    return render_template('login.html')


# LOGOUT
@app.route('/logout')
def logout():

    session.pop('user', None)

    flash('Logged out successfully!', 'success')

    return redirect('/login')


# Time formatter
def timestamp_to_string(epoch_time):

    return datetime.datetime.fromtimestamp(
        epoch_time
    ).strftime('%Y-%m-%d %H:%M')