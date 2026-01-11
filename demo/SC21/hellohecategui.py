import sys
sys.path.append("../..")

from flask import Flask, render_template, request
from ML_model import testnn
app = Flask(__name__)


@app.route('/', methods=['GET', 'POST'])
#def hello():
#    return 'Hello, World!'
def index():
     
	if request.method=='POST':
		print(request.form.getlist('option'))
		optimizefn=request.form.get('option')
		print(optimizefn)

		if optimizefn=='3':
			print("Optimizing for Throughput!") # do something
			print("Starting Neural Network training..... ")
			testnn.run_ML()

			print("Ready to push New model to Network!")
    
	return render_template('hello.html')

@app.route('/understanding_data', methods=['GET'])
def understanding_traffic():
        return render_template('understanding_traffic.html')


if __name__ == '__main__':
	app.run(debug = True)
