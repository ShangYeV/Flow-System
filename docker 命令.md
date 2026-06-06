手动安装，直接拉取
`docker pull python:3.12.13-slim`
`docker pull node:22-alpine`


启动所有服务

`docker-compose up -d`

停止所有服务

`docker-compose stop`

查看日志

`docker-compose logs -f frontend`

重启服务
`docker-compose restart backend`

重新构建
`docker-compose up -d --build backend`

停止并清理
`docker-compose down`

远程开发

https://zhuanlan.zhihu.com/p/1984581627179975340


