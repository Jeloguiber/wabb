from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import base64

app = Flask(__name__)
app.secret_key = "jel_log_secret"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///stories.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Separated Table: User (for registration/accounts)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)  # Plain text password (insecure!)
    # Relationship to connect to stories (one user can have many stories)
    # This creates the 'author' attribute on the Story object
    stories = db.relationship('Story', backref='author', lazy=True)

    def set_password(self, password):
        self.password = password  # Store plain text

    def check_password(self, password):
        return self.password == password  # Check plain text

# Separated Table: Story (for uploaded stories)
class Story(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    chapter = db.Column(db.Text, nullable=False)
    photo = db.Column(db.Text, nullable=False)  # Base64 encoded image
    # Foreign key to connect to User table (each story belongs to one user)
    # THIS IS THE FOREIGN KEY TO USER.ID
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/home')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if 'login' in request.form:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()
            if not username or not password:
                flash("Please enter username and password.", "error")
                return redirect(url_for('login'))
            user = User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                session['username'] = username
                flash("Logged in successfully!", "success")
                return redirect(url_for('home'))
            else:
                flash("Invalid username or password.", "error")
        elif 'register' in request.form:
            username = request.form.get('new_username', '').strip()
            password = request.form.get('new_password', '').strip()
            if not username or not password:
                flash("Please enter username and password.", "error")
                return redirect(url_for('login'))
            user = User.query.filter_by(username=username).first()
            if user:
                flash("Username already exists.", "error")
            else:
                new_user = User(username=username)
                new_user.set_password(password)
                db.session.add(new_user)
                db.session.commit()
                session['username'] = username
                flash("Registration successful! You are now logged in.", "success")
                return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash("Logged out.", "success")
    return redirect(url_for('index'))

@app.route('/create', methods=['GET', 'POST'])
def create():
    if 'username' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        chapter = request.form.get('chapter', '').strip()
        photo_file = request.files.get('photo')
        if not title or not chapter or not photo_file:
            flash("Please fill in all fields and upload a photo.", "error")
            return redirect(url_for('create'))
        photo_data = base64.b64encode(photo_file.read()).decode('utf-8')
        user = User.query.filter_by(username=session['username']).first()
        # The user's ID (author_id) is added when creating the new Story object
        new_story = Story(title=title, chapter=chapter, photo=photo_data, author_id=user.id)
        db.session.add(new_story)
        db.session.commit()
        flash("Story published!", "success")
        return redirect(url_for('library'))
    return render_template('create.html')

@app.route('/library')
def library():
    stories = Story.query.all()
    return render_template('library.html', stories=stories)

@app.route('/read/<int:story_id>')
def read_story(story_id):
    story = Story.query.get_or_404(story_id)
    return render_template('read.html', story=story)

@app.route('/edit/<int:story_id>', methods=['GET', 'POST'])
def edit_story(story_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    story = Story.query.get_or_404(story_id)
    user = User.query.filter_by(username=session['username']).first()
    if story.author_id != user.id:
        flash("You can only edit your own stories.", "error")
        return redirect(url_for('library'))
    if request.method == 'POST':
        story.title = request.form.get('title', '').strip()
        story.chapter = request.form.get('chapter', '').strip()
        photo_file = request.files.get('photo')
        if photo_file:
            story.photo = base64.b64encode(photo_file.read()).decode('utf-8')
        db.session.commit()
        flash("Story updated!", "success")
        return redirect(url_for('library'))
    return render_template('edit.html', story=story)

@app.route('/delete/<int:story_id>')
def delete_story(story_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    story = Story.query.get_or_404(story_id)
    user = User.query.filter_by(username=session['username']).first()
    if story.author_id != user.id:
        flash("You can only delete your own stories.", "error")
        return redirect(url_for('library'))
    db.session.delete(story)
    db.session.commit()
    flash("Story deleted!", "success")
    return redirect(url_for('library'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Creates both 'user' and 'story' tables
    app.run(debug=True)