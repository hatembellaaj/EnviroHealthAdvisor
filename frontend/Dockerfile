FROM nginx:alpine

WORKDIR /usr/share/nginx/html
COPY index.html ./
COPY i18n.json ./

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
