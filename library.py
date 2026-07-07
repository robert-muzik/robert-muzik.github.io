from flask import Flask, send_file, send_from_directory

app = Flask(__name__)

@app.route("/")
def index():
	return send_file("library.html")

@app.route("/<path:filename>")
def catch_all(filename):
	return send_from_directory(".", filename)

if __name__ == "__main__":
	app.run(debug=True)
