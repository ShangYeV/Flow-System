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


--build: - 重新构建镜像（不是容器，就像--force-recreate所做的那样），根据最新更改，通常情况下不会自动更新/构建它们。

--force-recreate: - 重新创建容器，这意味着像命令历史记录这样的内容会被保留，还有一些已安装的实用程序，因此，先前的容器必须停止，因此很多时候“不正确地”被滥用为停止和启动=重新启动容器的快捷方式，例如当使用环境变量进行运行时影响时，如php值配置，并希望立即、快速地查看它们。

停止并清理
`docker-compose down`

远程开发

https://zhuanlan.zhihu.com/p/1984581627179975340


