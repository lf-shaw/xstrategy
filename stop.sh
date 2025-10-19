#!/bin/bash
docker stop $(docker ps -a -q -f "name=^xstrategy-")
docker rm $(docker ps -a -q -f "name=^xstrategy-")