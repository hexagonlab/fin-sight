install:
	npm install

build:
	npm run build

start:
	pm2 start npm --name front -- start

stop:
	pm2 stop front

restart:
	pm2 restart front

pull:
	git pull

deploy: pull install build restart