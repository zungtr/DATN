// ĐỊNH TUYẾN: đường dẫn nào thì hiển thị trang nào
//   /login -> trang đăng nhập
//   /      -> trang chủ (thời khóa biểu)
import { createRouter, createWebHistory } from 'vue-router'
import { auth, loadMe, logout } from './auth'
import HomeView from './views/HomeView.vue'
import LoginView from './views/LoginView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: LoginView },
    { path: '/', component: HomeView },
    { path: '/:pathMatch(.*)*', redirect: '/' }, // đường dẫn lạ thì về trang chủ
  ],
})

// Chạy TRƯỚC mỗi lần chuyển trang: chưa đăng nhập thì bắt về trang đăng nhập
router.beforeEach(async (to) => {
  const loggedIn = auth.token !== null

  if (to.path === '/login') {
    // Đã đăng nhập rồi thì không cần vào trang đăng nhập nữa
    return loggedIn ? '/' : true
  }

  if (!loggedIn) {
    return '/login'
  }

  // Mới mở trang (hoặc vừa tải lại trang): lấy thông tin người đang đăng nhập
  if (auth.me === null) {
    try {
      await loadMe()
    } catch {
      logout()
      return '/login'
    }
  }
  return true
})

export default router
