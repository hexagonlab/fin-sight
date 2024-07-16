install:
	poetry install

run:
	uvicorn api.main:app --reload --port 8081

deploy:
	git pull
	poetry install
	pm2 restart back

start:
	pm2 start "uvicorn api.main:app --root-path /v1 --port 8081" --name back
	
stop:
	pm2 stop back

restart:
	pm2 restart back
