# # 开发阶段 Dockerfile
# FROM node:22-alpine

# WORKDIR /app

# # 复制依赖文件并安装
# COPY package*.json ./
# RUN npm install

# # 暴露Vue开发服务器端口（通常为8080）
# EXPOSE 8080

# # 启动Vue开发服务器
# CMD ["npm", "run", "serve"]

# frontend/Dockerfile
FROM node:18-alpine as build-stage

# 设置环境变量（构建时）
ARG VUE_APP_API_URL
ARG VUE_APP_UPLOAD_URL
ENV VUE_APP_API_URL=$VUE_APP_API_URL
ENV VUE_APP_UPLOAD_URL=$VUE_APP_UPLOAD_URL
ENV NODE_ENV=production

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .

# 显示环境变量（调试）
RUN echo "构建环境变量:"
RUN echo "API_URL: $VUE_APP_API_URL"
RUN echo "UPLOAD_URL: $VUE_APP_UPLOAD_URL"

RUN npm run build

# 生产阶段
FROM nginx:alpine
COPY --from=build-stage /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]