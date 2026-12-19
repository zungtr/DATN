// ĐIỂM KHỞI ĐỘNG CỦA FRONTEND: tạo ứng dụng Vue, gắn router rồi hiển thị vào thẻ <div id="app"> trong index.html
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './style.css'

const app = createApp(App)
app.use(router)
app.mount('#app')
