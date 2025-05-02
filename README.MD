# build specific docker only
sudo docker compose build simulator

#
sudo docker compose up

#
sudo docker compose logs simulator

#
docker compose config --services
docker inspect --format='{{json .State.Health}}' mosquitto | jq