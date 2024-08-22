install:
	pnpm install

run:
	pnpm dev

build:
	pnpm run build

start:
	pm2 start pnpm --name front -- start

stop:
	pm2 stop front

restart:
	pm2 restart front

pull:
	git pull

deploy: pull install build restart