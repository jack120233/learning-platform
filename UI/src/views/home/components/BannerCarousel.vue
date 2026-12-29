<template>
  <section class="hero" aria-labelledby="hero-title">
    <div class="copy">
      <div class="badge"><el-icon><School /></el-icon> 职业技能课堂</div>
      <h1 id="hero-title">把课堂所学，<br />用在工作现场</h1>
      <p>从基础知识到岗位实操，跟着系统课程逐步掌握职业技能。</p>
      <router-link to="/courses">浏览全部课程 <el-icon><Right /></el-icon></router-link>
    </div>

    <!-- 用连续的阶梯展示从理解到应用的学习路径。 -->
    <div class="stage">
      <svg viewBox="0 0 440 230" aria-hidden="true">
        <defs>
          <linearGradient id="step-face" x2="0" y2="1">
            <stop stop-color="#a5f4ff" />
            <stop offset="1" stop-color="#5b9fff" stop-opacity=".15" />
          </linearGradient>
          <g id="book">
            <path d="M0 0 76 -38 148 -2 72 36Z" fill="#e5fbff" />
            <path d="M0 0 72 36V54L0 18Z" fill="#70b2ff" />
            <path d="M72 36 148 -2V16L72 54Z" fill="white" />
            <path d="M0 18 72 54 148 16" fill="none" stroke="#285cd2" stroke-width="4" />
            <path d="M19 -9 91 27" stroke="#91d9fa" stroke-width="3" />
          </g>
        </defs>
        <g fill="url(#step-face)">
          <path d="M34 145h72v78H34zM144 103h72v120h-72zM254 61h72v162h-72z" opacity=".42" />
        </g>
        <use href="#book" x="0" y="158" />
        <use href="#book" x="110" y="116" />
        <use href="#book" x="220" y="74" />
        <path d="M44 106 Q84 24 181 40 T294 6" stroke="white" stroke-dasharray="5 7" stroke-width="2" fill="none" />
        <path d="M294 72V6" stroke="#fff" stroke-width="4" />
        <path d="M294 6q18 -9 34 0t34 0v33q-18 9 -34 0t-34 0Z" fill="#ffdb82" />
        <circle cx="44" cy="106" r="6" fill="#ffdb82" />
      </svg>
      <ul>
        <li><el-icon><Reading /></el-icon>体系化进阶</li>
        <li><el-icon><Suitcase /></el-icon>实战导向</li>
        <li><el-icon><Iphone /></el-icon>随时随地学习</li>
      </ul>
    </div>
  </section>
</template>

<style scoped>
.hero {
  display: grid;
  grid-template-columns: 1fr 1fr;
  align-items: center;
  gap: 24px;
  padding: clamp(28px, 4vw, 56px) 6%;
  color: white;
  border-radius: 24px;
  background:
    radial-gradient(ellipse at 88% 28%, #75f4ff80, transparent 38%),
    radial-gradient(ellipse at 56% 120%, #7295ff99, transparent 48%),
    linear-gradient(116deg, #172b77, #174fc0 54%, #149fce);
  box-shadow: 0 15px 36px #1c4baf24;
}
.badge, a, li {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  font-weight: 600;
}
.badge { color: #c3f5ff; letter-spacing: 2px; font-size: 15px; }
.badge i, li i { font-size: 22px; }
h1 {
  margin: 18px 0 14px;
  color: white;
  font-size: clamp(36px, 4.3vw, 60px);
  line-height: 1.2;
  letter-spacing: .035em;
}
p { margin: 0 0 26px; max-width: 25em; color: #e8f3ff; line-height: 1.8; font-size: 17px; }
a {
  padding: 14px 24px;
  border-radius: 12px;
  background: white;
  color: #174cae;
  box-shadow: 0 6px 16px #09277544;
  text-decoration: none;
}
a:hover { background: #e0f8ff; }
.stage {
  background: linear-gradient(135deg, #ffffff24, #ffffff09);
  border: 1px solid #ffffff54;
  border-radius: 22px;
  padding: 24px 16px 16px;
  box-shadow: 0 14px 32px #0e348822;
}
svg { display: block; width: 90%; margin: auto; transform: translateX(6%); }
ul { display: flex; padding: 0; margin: 8px 0 0; gap: 8px; }
li {
  flex: 1;
  justify-content: center;
  padding: 15px 0;
  background: #f6fcff;
  color: #153977;
  font-size: 14px;
  border-radius: 12px;
}
li i { color: #1761cb; }
@media (max-width: 1120px) {
  li { flex-direction: column; font-size: 13px; }
}
@media (max-width: 760px) {
  .hero { grid-template-columns: 1fr; padding: 26px 18px 18px; border-radius: 18px; }
  p { font-size: 15px; margin-bottom: 18px; }
  .stage { padding: 12px 6px 6px; border-radius: 14px; }
  svg { max-width: 290px; }
  ul { gap: 4px; }
  li { padding: 10px 0; font-size: 12px; gap: 6px; }
}
</style>
