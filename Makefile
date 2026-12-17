.PHONY: install test up run
install:
	python3 -m pip install -r requirements-dev.txt
test:
	python3 -m unittest tests.test_service
up:
	docker compose up --build -d --wait --wait-timeout 300
run:
	uvicorn api.main:app --no-access-log
config:
	@umask 077 && python3 -c "import secrets; f=open('.env','x'); f.write('POSTGRES_PASSWORD='+secrets.token_hex(24)+'\n'+'JWT_SECRET='+secrets.token_hex(48)+'\n'); f.close()"
	@chmod 600 .env
