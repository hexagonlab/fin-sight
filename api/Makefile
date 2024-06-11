install:
	poetry install

run:
	uvicorn api.main:app --reload --port 8081

run-car:
	uvicorn car.main:app --reload --port 8082	

deploy:
	git pull
	poetry install
	pm2 restart back

deploy-car:
	git pull
	poetry install
	pm2 restart car

start:
	pm2 start "uvicorn api.main:app --port 8081" --name back

start-car:
	pm2 start "uvicorn car.main:app --root-path /v2/ --port 8082" --name car
	
stop:
	pm2 stop back

stop-car:
	pm2 stop car

restart:
	pm2 restart back

restart-car:
	pm2 restart car