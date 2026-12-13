(() => {
  "use strict";

  const STORE = "skillswap-demo-v1";
  const CATEGORIES = ["All skills", "Technology", "Design", "Languages", "Business", "Creative", "Other"];
  const ICONS = {
    Technology: "bi-code-slash",
    Design: "bi-palette",
    Languages: "bi-translate",
    Business: "bi-graph-up-arrow",
    Creative: "bi-camera",
    Other: "bi-stars"
  };
  const SEED = {
    users: [
      { id: "maya", name: "Maya Patel", email: "maya@skillswap.demo", password: "swap123", college: "University of California, Berkeley", major: "Computer Science", bio: "Curious computer science student who loves building useful things and helping others get started with code. Always up for a good learning session.", offered: [{ name: "Python", category: "Technology", level: "Advanced" }, { name: "Data analysis", category: "Technology", level: "Intermediate" }], wanted: ["Java", "Public speaking"], availability: "Weekday evenings", location: "Berkeley, CA", color: "lavender" },
      { id: "leo", name: "Leo Kim", email: "leo@skillswap.demo", college: "Stanford University", major: "Software Engineering", bio: "Building thoughtful software, one project at a time. I enjoy making Java approachable for beginners.", offered: [{ name: "Java", category: "Technology", level: "Advanced" }, { name: "Algorithms", category: "Technology", level: "Intermediate" }], wanted: ["Python", "UI design"], availability: "Weekends", location: "Palo Alto, CA", color: "mint" },
      { id: "sophia", name: "Sophia Chen", email: "sophia@skillswap.demo", college: "California College of the Arts", major: "Interaction Design", bio: "Design student exploring how small thoughtful details can make digital products feel human.", offered: [{ name: "Figma", category: "Design", level: "Advanced" }, { name: "UI design", category: "Design", level: "Intermediate" }], wanted: ["React", "Photography"], availability: "Flexible", location: "San Francisco, CA", color: "rose" },
      { id: "james", name: "James Rivera", email: "james@skillswap.demo", college: "San Francisco State University", major: "Business Administration", bio: "I help student founders tell a clearer story and turn big ideas into doable first steps.", offered: [{ name: "Marketing", category: "Business", level: "Advanced" }, { name: "Pitch decks", category: "Business", level: "Intermediate" }], wanted: ["Spanish", "Data analysis"], availability: "Weekday afternoons", location: "San Francisco, CA", color: "sky" },
      { id: "amina", name: "Amina Hassan", email: "amina@skillswap.demo", college: "San Jose State University", major: "Linguistics", bio: "Language lover and patient conversation partner. Let's make practicing a new language feel less intimidating.", offered: [{ name: "Arabic", category: "Languages", level: "Native" }, { name: "French", category: "Languages", level: "Advanced" }], wanted: ["Python", "Illustration"], availability: "Weekday evenings", location: "San Jose, CA", color: "peach" },
      { id: "noah", name: "Noah Williams", email: "noah@skillswap.demo", college: "University of Southern California", major: "Film & Media Studies", bio: "Photographer, editor, and all-around creative. Happy to share practical tips for telling stories visually.", offered: [{ name: "Photography", category: "Creative", level: "Advanced" }, { name: "Video editing", category: "Creative", level: "Intermediate" }], wanted: ["Figma", "French"], availability: "Weekends", location: "Los Angeles, CA", color: "gold" },
      { id: "priya", name: "Priya Nair", email: "priya@skillswap.demo", college: "UCLA", major: "Computer Science", bio: "Frontend developer in progress. I love turning complicated ideas into clean, friendly interfaces.", offered: [{ name: "React", category: "Technology", level: "Intermediate" }, { name: "JavaScript", category: "Technology", level: "Advanced" }], wanted: ["Python", "Figma"], availability: "Flexible", location: "Los Angeles, CA", color: "blue" }
    ],
    requests: [
      { id: "r1", from: "leo", to: "maya", offering: "Java", learning: "Python", status: "pending", createdAt: Date.now() - 1000 * 60 * 45 },
      { id: "r2", from: "maya", to: "sophia", offering: "Python", learning: "Figma", status: "pending", createdAt: Date.now() - 1000 * 60 * 60 * 5 },
      { id: "r3", from: "james", to: "maya", offering: "Marketing", learning: "Data analysis", status: "accepted", createdAt: Date.now() - 1000 * 60 * 60 * 26 }
    ],
    notifications: [
      { id: "n1", userId: "maya", kind: "request", text: "Leo Kim sent you an exchange request.", requestId: "r1", createdAt: Date.now() - 1000 * 60 * 45, read: false },
      { id: "n2", userId: "maya", kind: "accepted", text: "Your exchange request to James Rivera was accepted.", requestId: "r3", createdAt: Date.now() - 1000 * 60 * 60 * 26, read: false },
      { id: "n3", userId: "maya", kind: "tip", text: "Your profile is looking good. Add a profile photo to complete it.", createdAt: Date.now() - 1000 * 60 * 60 * 50, read: true }
    ],
    session: null
  };
  const app = document.getElementById("app");
  let state = loadState();
  let requestTab = "incoming";
  let discoverQuery = "";
  let discoverCategory = "All skills";

  function loadState() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORE));
      if (saved && Array.isArray(saved.users) && Array.isArray(saved.requests)) return saved;
    } catch (error) {
      console.warn("SkillSwap demo data could not be loaded; restoring the sample data.", error);
    }
    const initial = structuredClone(SEED);
    saveState(initial);
    return initial;
  }

  function saveState(next = state) {
    try {
      localStorage.setItem(STORE, JSON.stringify(next));
    } catch (error) {
      console.error("SkillSwap could not save demo data to localStorage.", error);
      toast("Your browser couldn't save this change. Check local storage settings.");
    }
  }

  function currentUser() {
    return state.users.find(user => user.id === state.session) || null;
  }

  function userById(id) {
    return state.users.find(user => user.id === id);
  }

  function esc(value = "") {
    return String(value).replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  }

  function initials(name = "") {
    return name.trim().split(/\s+/).slice(0, 2).map(part => part[0] || "").join("").toUpperCase();
  }

  function avatar(user, size = "") {
    return `<span class="avatar ${size} ${user?.color || "lavender"}" aria-label="${esc(user?.name || "Student")}">${user?.photo ? `<img src="${esc(user.photo)}" alt="">` : esc(initials(user?.name || "Student"))}</span>`;
  }

  function route() {
    const hash = location.hash.replace(/^#\/?/, "") || "";
    const [page = "", query = ""] = hash.split("?");
    return { page: page || (currentUser() ? "dashboard" : "home"), params: new URLSearchParams(query) };
  }

  function navigate(page) {
    location.hash = `/${page}`;
    closeSidebar();
  }

  function toast(message) {
    const region = document.getElementById("toast-region");
    if (!region) return;
    const item = document.createElement("div");
    item.className = "toast";
    item.innerHTML = `<i class="bi bi-check-circle-fill"></i><span>${esc(message)}</span>`;
    region.appendChild(item);
    window.setTimeout(() => item.remove(), 3500);
  }

  function openSidebar() {
    document.querySelector(".sidebar")?.classList.add("open");
  }

  function closeSidebar() {
    document.querySelector(".sidebar")?.classList.remove("open");
  }

  function unreadCount() {
    const user = currentUser();
    return state.notifications.filter(item => item.userId === user?.id && !item.read).length;
  }

  function shell(page, body, title) {
    const user = currentUser();
    const incoming = state.requests.filter(item => item.to === user.id && item.status === "pending").length;
    const navItems = [
      ["dashboard", "grid-1x2", "Overview"],
      ["discover", "compass", "Discover skills"],
      ["requests", "arrow-left-right", "Exchange requests", incoming],
      ["profile", "person", "My profile"],
      ["notifications", "bell", "Notifications", unreadCount()]
    ];
    const nav = navItems.map(([href, icon, label, count]) => `<a class="nav-item ${page === href ? "active" : ""}" href="#/${href}"><i class="bi bi-${icon}"></i><span>${label}</span>${count ? `<b class="nav-count">${count}</b>` : ""}</a>`).join("");
    const mobile = [["dashboard", "grid-1x2", "Home"], ["discover", "compass", "Discover"], ["requests", "arrow-left-right", "Requests"], ["profile", "person", "Profile"]].map(([href, icon, label]) => `<a class="${page === href ? "active" : ""}" href="#/${href}"><i class="bi bi-${icon}"></i>${label}</a>`).join("");
    return `<div class="app-shell">
      <aside class="sidebar">
        <a class="brand" href="#/dashboard"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a>
        <div class="nav-caption">Workspace</div><nav class="side-nav">${nav}</nav>
        <div class="sidebar-bottom">
          <div class="sidebar-help"><strong>Learning together</strong><p>A little knowledge goes a long way. Keep sharing what you know.</p><button data-action="discover">Explore the community <i class="bi bi-arrow-right"></i></button></div>
          <div class="sidebar-profile">${avatar(user, "sm")}<div><strong>${esc(user.name)}</strong><small>Student member</small></div><button class="profile-more" aria-label="Log out" data-action="logout"><i class="bi bi-box-arrow-right"></i></button></div>
        </div>
      </aside>
      <main class="main-area">
        <header class="topbar"><button class="icon-btn mobile-menu" aria-label="Open menu" data-action="menu"><i class="bi bi-list"></i></button><span class="topbar-title">${title}</span><div class="topbar-right"><span class="topbar-greeting">Good ${greeting()}, ${esc(user.name.split(" ")[0])}</span><a class="icon-btn" href="#/notifications" aria-label="Notifications"><i class="bi bi-bell"></i>${unreadCount() ? '<span class="notification-dot"></span>' : ""}</a>${avatar(user, "sm")}</div></header>
        <div class="page-content">${body}</div>
      </main><nav class="mobile-nav">${mobile}</nav>
    </div>`;
  }

  function greeting() {
    const hour = new Date().getHours();
    return hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening";
  }

  function landing() {
    const people = state.users.filter(user => user.id !== currentUser()?.id).slice(0, 3);
    return `<header class="landing-nav"><a class="brand" href="#/"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a>
      <nav class="landing-links"><a href="#how-it-works">How it works</a><a href="#categories">Explore skills</a><a href="#stories">Community stories</a></nav>
      <div class="landing-actions">${currentUser() ? '<a class="btn btn-outline" href="#/dashboard">My dashboard</a>' : '<a class="btn btn-outline" href="#/login">Log in</a>'}<a class="btn btn-primary" href="${currentUser() ? "#/discover" : "#/register"}">${currentUser() ? "Find a skill" : "Get started"} <i class="bi bi-arrow-up-right"></i></a></div>
    </header>
    <main>
      <section class="hero"><div class="hero-inner"><div class="hero-copy"><span class="eyebrow">Share Your Skills. Discover New Possibilities.</span><h1>Learn something new. <span>Teach what you know.</span></h1><p>Meet students who want to swap skills, share ideas, and grow together — no price tag required.</p><div class="hero-buttons"><a class="btn btn-primary" href="#/register">Find your learning partner <i class="bi bi-arrow-right"></i></a><a class="btn btn-outline" href="#how-it-works">See how it works</a></div>
      <form class="hero-search" data-form="landing-search"><i class="bi bi-search"></i><input name="search" aria-label="Search a skill" placeholder="What would you like to learn?"><button class="btn btn-primary btn-sm">Explore skills</button></form></div>
      <div class="hero-visual" aria-hidden="true"><div class="hero-orbit"></div><div class="hero-illustration"><i class="bi bi-arrow-left-right"></i></div><div class="float-card top"><span class="float-icon"><i class="bi bi-code-slash"></i></span><span><strong>Python for Figma</strong><small>A skill swap in progress</small></span></div><div class="float-card bottom"><span class="avatar sm">JL</span><span><strong>Good things grow together</strong><small>Join 2,400+ curious students</small></span></div></div></div></section>
      <section id="how-it-works" class="landing-section white"><div class="landing-container"><div class="center-heading"><span class="eyebrow">Simple by design</span><h2>Learning is better when it goes both ways</h2><p>SkillSwap makes it easy to find your people, trade what you know, and keep moving forward.</p></div><div class="steps-grid"><article class="card step-card"><span class="step-number">01</span><h3>Share your skills</h3><p>Add the things you can teach and the skills you’re excited to learn. Your next learning partner is already out there.</p></article><article class="card step-card"><span class="step-number">02</span><h3>Find your match</h3><p>Explore student profiles by skill, see what they’re looking for, and find a swap that works for both of you.</p></article><article class="card step-card"><span class="step-number">03</span><h3>Learn together</h3><p>Send a request, agree on a time, and share knowledge at your own pace. Good things grow when they’re shared.</p></article></div></div></section>
      <section id="categories" class="landing-section"><div class="landing-container"><div class="center-heading"><span class="eyebrow">A little bit of everything</span><h2>What would you love to learn?</h2><p>From your first line of code to a new language, there’s a student ready to help you get started.</p></div><div class="category-grid">${categoryCards()}</div></div></section>
      <section class="landing-section white"><div class="landing-container"><div class="section-head"><div><span class="eyebrow">Meet your community</span><h2 class="section-title" style="margin-top:8px">Students who love to share</h2></div><a class="link-button" href="#/discover">Meet everyone <i class="bi bi-arrow-right"></i></a></div><div class="student-grid">${people.map(person => `<article class="card student-card"><div class="student-top">${avatar(person)}<div><h3>${esc(person.name)}</h3><p>${esc(person.college)}</p></div></div><div class="student-skills">${person.offered.slice(0, 2).map(skill => `<span class="tag">${esc(skill.name)}</span>`).join("")}</div></article>`).join("")}</div></div></section>
      <section class="landing-section"><div class="landing-container"><div class="center-heading"><span class="eyebrow">Why SkillSwap</span><h2>More than a skill. A new perspective.</h2><p>Learning from a peer makes room for connection, confidence, and the kind of growth that sticks.</p></div><div class="benefit-grid"><article class="card benefit-card"><span class="category-icon"><i class="bi bi-people"></i></span><h3>Real peer connections</h3><p>Learn with students who understand your world and are figuring things out right alongside you.</p></article><article class="card benefit-card"><span class="category-icon"><i class="bi bi-gift"></i></span><h3>Sharing, not spending</h3><p>Your curiosity is currency here. Trade skills and time — no fees, subscriptions, or awkward invoices.</p></article><article class="card benefit-card"><span class="category-icon"><i class="bi bi-lightning"></i></span><h3>Learning that feels human</h3><p>Go at your own pace with friendly, one-on-one sessions shaped around what you actually need.</p></article></div></div></section>
      <section id="stories" class="landing-section white"><div class="landing-container"><div class="center-heading"><span class="eyebrow">Kind words, shared freely</span><h2>Small swaps. Big possibilities.</h2></div><div class="testimonial-grid"><article class="card testimonial-card"><span class="quote-mark">“</span><p>I wanted to learn design but didn’t know where to start. A few sessions with another student made it feel possible — and we’re still swapping ideas.</p><div class="testimonial-author"><span class="avatar sm">AP</span><span><strong>Alex P.</strong><span>Student, UC Davis</span></span></div></article><article class="card testimonial-card"><span class="quote-mark">“</span><p>Teaching someone Python helped me understand it better than any tutorial. I came for the skill swap and found a great friend.</p><div class="testimonial-author"><span class="avatar sm">MK</span><span><strong>Mei K.</strong><span>Student, UCLA</span></span></div></article><article class="card testimonial-card"><span class="quote-mark">“</span><p>It’s a lovely reminder that everyone has something valuable to share. I learned French and got much more confident along the way.</p><div class="testimonial-author"><span class="avatar sm">DR</span><span><strong>Daniel R.</strong><span>Student, NYU</span></span></div></article></div></div></section>
      <section class="cta-section"><h2>Your next great idea starts with a conversation.</h2><p>Share what you know. Find what you’re looking for. Start swapping today.</p><a class="btn" href="${currentUser() ? "#/discover" : "#/register"}">Join the community <i class="bi bi-arrow-right"></i></a></section>
    </main><footer class="landing-footer"><a class="brand" href="#/"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><p>© ${new Date().getFullYear()} SkillSwap. Made for curious minds.</p><nav><a href="#how-it-works">How it works</a><a href="#/login">Log in</a><a href="#/register">Join us</a></nav></footer>`;
  }

  function categoryCards() {
    const cats = [
      ["Technology", "bi-code-slash", "Code, data & digital skills"],
      ["Design", "bi-palette", "Make ideas feel real"],
      ["Languages", "bi-translate", "Words open new worlds"],
      ["Business", "bi-graph-up-arrow", "Ideas, plans & pitches"],
      ["Creative", "bi-camera", "Create something together"],
      ["Other", "bi-stars", "There’s always more to learn"]
    ];
    return cats.map(([name, icon, desc]) => `<a class="card category-card" href="#/discover?category=${encodeURIComponent(name)}"><span class="category-icon"><i class="bi ${icon}"></i></span><strong>${name}</strong><span>${desc}</span></a>`).join("");
  }

  function dashboard() {
    const user = currentUser();
    const incoming = state.requests.filter(request => request.to === user.id && request.status === "pending");
    const outgoing = state.requests.filter(request => request.from === user.id && request.status === "pending");
    const accepted = state.requests.filter(request => (request.from === user.id || request.to === user.id) && request.status === "accepted");
    const profileScore = Math.min(100, 25 + (user.bio ? 25 : 0) + (user.offered.length ? 25 : 0) + (user.wanted.length ? 15 : 0) + (user.photo ? 10 : 0));
    const activities = state.notifications.filter(item => item.userId === user.id).slice().sort((a, b) => b.createdAt - a.createdAt).slice(0, 3);
    const recs = state.users.filter(person => person.id !== user.id).slice(0, 3);
    return shell("dashboard", `    <section class="greeting-banner"><div><span class="eyebrow">Your learning journey</span><h1>Good ${greeting()}, ${esc(user.name.split(" ")[0])} <i class="bi bi-stars" aria-hidden="true"></i></h1><p>Every new skill starts with a conversation. What will you explore today?</p></div><a class="btn btn-primary" href="#/discover">Find a skill partner <i class="bi bi-arrow-right"></i></a></section>
      <section class="stat-grid"><article class="card stat-card"><span class="stat-icon"><i class="bi bi-lightbulb"></i></span><div><strong>${user.offered.length}</strong><span>Skills you can share</span></div></article><article class="card stat-card"><span class="stat-icon"><i class="bi bi-book"></i></span><div><strong>${user.wanted.length}</strong><span>Skills to discover</span></div></article><article class="card stat-card"><span class="stat-icon"><i class="bi bi-inbox"></i></span><div><strong>${incoming.length}</strong><span>Incoming requests</span></div></article><article class="card stat-card"><span class="stat-icon"><i class="bi bi-people"></i></span><div><strong>${accepted.length}</strong><span>Active exchanges</span></div></article></section>
      <div class="dashboard-grid"><div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">Your skill profile</h2><p>A little more about you helps the right people find you.</p></div><a class="link-button" href="#/profile">Edit profile <i class="bi bi-arrow-right"></i></a></div><div class="profile-progress"><span class="muted" style="font-size:10px">Profile completion</span><div class="mini-progress"><span style="width:${profileScore}%"></span></div><strong style="font-size:11px">${profileScore}%</strong></div>${user.offered.slice(0, 3).map(skill => `<div class="skill-row"><span class="skill-symbol"><i class="bi ${ICONS[skill.category] || ICONS.Other}"></i></span><div class="skill-row-info"><strong>${esc(skill.name)}</strong><small>${esc(skill.level)} · ${esc(skill.category)}</small></div><span class="tag green">Teaching</span></div>`).join("")}${user.offered.length === 0 ? `<div class="empty-state"><p>Add a skill you can share to get started.</p><button class="btn btn-primary btn-sm" data-action="edit-profile">Add your skills</button></div>` : ""}</section>
      <section class="card content-card"><div class="section-head"><div><h2 class="section-title">Recent activity</h2><p>Your latest community updates.</p></div><a class="link-button" href="#/notifications">View all</a></div>${activities.length ? activities.map(item => `<div class="activity-row"><span class="skill-symbol"><i class="bi ${item.kind === "request" ? "bi-arrow-left-right" : item.kind === "accepted" ? "bi-check2-circle" : "bi-stars"}"></i></span><div><p>${esc(item.text)}</p><small>${timeAgo(item.createdAt)}</small></div></div>`).join("") : `<div class="empty-state"><p>Your recent updates will show up here.</p></div>`}</section></div>
      <div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">People to learn with</h2><p>Students sharing their skills.</p></div><a class="link-button" href="#/discover">See all</a></div>${recs.map(person => `<div class="recommend-card">${avatar(person, "sm")}<div class="recommend-info"><strong>${esc(person.name)}</strong><small>${esc(person.offered[0]?.name || "New skills")} · ${esc(person.college)}</small></div><span class="percent">${matchScore(user, person)}% match</span></div>`).join("")}</section>
      <section class="card content-card"><div class="section-head"><div><h2 class="section-title">Exchange requests</h2><p>${incoming.length ? `${incoming.length} waiting for your reply` : "Keep an eye on your swaps."}</p></div><a class="link-button" href="#/requests">Manage</a></div>${incoming.slice(0, 2).length ? incoming.slice(0, 2).map(request => { const person = userById(request.from); return `<div class="recommend-card">${avatar(person, "sm")}<div class="recommend-info"><strong>${esc(person.name)}</strong><small>Offers ${esc(request.offering)} for ${esc(request.learning)}</small></div><span class="tag amber">New</span></div>`; }).join("") : `<div class="empty-state" style="padding:20px 10px"><span class="empty-icon"><i class="bi bi-inbox"></i></span><h3>All caught up</h3><p>New learning requests will appear here.</p></div>`}<a class="btn btn-outline btn-sm" style="width:100%;margin-top:8px" href="#/requests">View all requests <i class="bi bi-arrow-right"></i></a></section>
      <section class="card content-card"><div class="section-head"><div><h2 class="section-title">Quick actions</h2></div></div><div style="display:grid;gap:8px"><a class="btn btn-soft btn-sm" href="#/discover"><i class="bi bi-search"></i> Discover a new skill</a><button class="btn btn-outline btn-sm" data-action="edit-profile"><i class="bi bi-pencil"></i> Update my profile</button><a class="btn btn-outline btn-sm" href="#/requests"><i class="bi bi-arrow-left-right"></i> Check my exchanges</a></div></section></div></div>`, "Overview");
  }

  function matchScore(user, person) {
    const offers = person.offered.map(skill => skill.name.toLowerCase());
    const wanted = user.wanted.map(skill => skill.toLowerCase());
    const interests = person.wanted.map(skill => skill.toLowerCase());
    const userOffers = user.offered.map(skill => skill.name.toLowerCase());
    const common = offers.filter(skill => wanted.includes(skill)).length + interests.filter(skill => userOffers.includes(skill)).length;
    return Math.min(99, 72 + common * 12);
  }

  function publicShell(body) {
    return `<header class="landing-nav"><a class="brand" href="#/"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><nav class="landing-links"><a href="#how-it-works">How it works</a><a href="#/discover">Explore skills</a></nav><div class="landing-actions"><a class="btn btn-outline" href="#/login">Log in</a><a class="btn btn-primary" href="#/register">Get started <i class="bi bi-arrow-up-right"></i></a></div></header><main class="page-content">${body}</main>`;
  }

  function discover(params = new URLSearchParams()) {
    if (params.get("category")) discoverCategory = params.get("category");
    if (params.has("search")) discoverQuery = params.get("search");
    const user = currentUser();
    const query = discoverQuery.trim().toLowerCase();
    const people = state.users.filter(person => person.id !== user?.id).filter(person => {
      const matchesCategory = discoverCategory === "All skills" || person.offered.some(skill => skill.category === discoverCategory);
      const searchable = `${person.name} ${person.college} ${person.major} ${person.bio} ${person.offered.map(skill => `${skill.name} ${skill.category} ${skill.level}`).join(" ")} ${person.wanted.join(" ")}`.toLowerCase();
      return matchesCategory && (!query || searchable.includes(query));
    });
    const chips = CATEGORIES.map(category => `<button class="filter-chip ${discoverCategory === category ? "active" : ""}" data-action="category" data-category="${esc(category)}">${esc(category)}</button>`).join("");
    const cards = people.map(person => `<article class="card discover-card"><div class="discover-card-head">${avatar(person)}<div class="discover-student"><h3>${esc(person.name)}</h3><p>${esc(person.college)}</p><p>${esc(person.major)}</p></div><span class="online-status" title="Available to connect"></span></div><p class="discover-bio">${esc(person.bio)}</p>${person.offered.slice(0, 2).map(skill => `<div class="offering" style="margin-bottom:7px"><small>Can teach · ${esc(skill.category)}</small><strong>${esc(skill.name)}</strong><span>${esc(skill.level)} experience · ${esc(person.availability)}</span></div>`).join("")}<div class="wanted"><small>Hoping to learn</small>${person.wanted.slice(0, 3).map(skill => `<span class="tag">${esc(skill)}</span>`).join("")}</div><div class="discover-actions"><a class="btn btn-outline btn-sm" href="#/profile?id=${encodeURIComponent(person.id)}">View profile</a>${user ? `<button class="btn btn-primary btn-sm" data-action="send-request" data-user="${esc(person.id)}"><i class="bi bi-arrow-left-right"></i> Request swap</button>` : `<a class="btn btn-primary btn-sm" href="#/register"><i class="bi bi-arrow-left-right"></i> Join to swap</a>`}</div></article>`).join("");
    const body = `<div class="page-heading"><div><h1>Discover your next skill</h1><p>Find students who can teach what you’d love to learn.</p></div></div><div class="discover-tools"><div class="discover-search"><i class="bi bi-search"></i><input class="search-input" id="discover-search" type="search" placeholder="Search a skill, student, or college..." value="${esc(discoverQuery)}" aria-label="Search skills and students"></div><button class="btn btn-outline" data-action="clear-search"><i class="bi bi-arrow-counterclockwise"></i> Clear</button></div><div class="filter-chips">${chips}</div><p class="results-label">${people.length} ${people.length === 1 ? "student" : "students"} to explore${query ? ` for “${esc(discoverQuery)}”` : ""}</p><div class="discover-grid">${cards || `<div class="card empty-state" style="grid-column:1/-1"><span class="empty-icon"><i class="bi bi-search"></i></span><h3>No matches just yet</h3><p>Try a different search or category. New students join the community all the time.</p><button class="btn btn-outline btn-sm" data-action="clear-search">Clear filters</button></div>`}</div>`;
    if (user) return shell("discover", body, "Discover skills");
    return publicShell(body);
  }

  function profile(params = new URLSearchParams()) {
    const user = currentUser();
    const viewed = params.get("id") ? userById(params.get("id")) : user;
    if (!viewed) {
      const empty = `<section class="card empty-state"><h3>We couldn’t find that profile</h3><a class="btn btn-primary btn-sm" href="#/discover">Back to discover</a></section>`;
      return user ? shell("profile", empty, "Student profile") : publicShell(empty);
    }
    const own = user?.id === viewed.id;
    const offered = viewed.offered.length ? viewed.offered.map(skill => `<div class="profile-skill"><div><strong>${esc(skill.name)}</strong><small>${esc(skill.category)} · ${esc(skill.level)}</small></div><span class="tag green">Can teach</span></div>`).join("") : `<div class="empty-state"><p>No teaching skills added yet.</p></div>`;
    const wanted = viewed.wanted.length ? viewed.wanted.map(skill => `<span class="tag">${esc(skill)}</span>`).join("") : `<span class="muted" style="font-size:11px">No learning goals added yet.</span>`;
    const body = `<section class="card profile-hero"><div class="profile-cover"></div><div class="profile-main">${avatar(viewed, "lg")}<div class="profile-main-info"><h1>${esc(viewed.name)}</h1><p>${esc(viewed.major || "Student")} · ${esc(viewed.college || "College not added")}</p></div>${own ? `<button class="btn btn-outline btn-sm" data-action="edit-profile"><i class="bi bi-pencil"></i> Edit profile</button>` : user ? `<button class="btn btn-primary btn-sm" data-action="send-request" data-user="${esc(viewed.id)}"><i class="bi bi-arrow-left-right"></i> Request a swap</button>` : `<a class="btn btn-primary btn-sm" href="#/register">Join to request a swap</a>`}</div></section>
      <div class="profile-columns"><div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">A little about ${own ? "me" : esc(viewed.name.split(" ")[0])}</h2></div></div><p class="bio-copy">${esc(viewed.bio || "This student hasn’t added a bio yet.")}</p><div style="display:flex;gap:20px;flex-wrap:wrap;margin-top:18px;color:#737c90;font-size:10px"><span><i class="bi bi-geo-alt"></i> ${esc(viewed.location || "Location not added")}</span><span><i class="bi bi-clock"></i> ${esc(viewed.availability || "Availability flexible")}</span></div></section><section class="card content-card"><div class="section-head"><div><h2 class="section-title">Skills I can share</h2><p>Things I’d love to teach you.</p></div></div>${offered}</section></div><div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">Skills I want to learn</h2><p>Curiosity keeps us growing.</p></div></div><div class="student-skills">${wanted}</div></section><section class="card content-card"><h2 class="section-title">Learning preferences</h2><div class="profile-skill" style="margin-top:12px"><div><strong>Availability</strong><small>${esc(viewed.availability || "Flexible")}</small></div><i class="bi bi-calendar3 muted"></i></div><div class="profile-skill"><div><strong>Session style</strong><small>One-on-one, online or on campus</small></div><i class="bi bi-chat-dots muted"></i></div></section></div></div>`;
    return user ? shell("profile", body, own ? "My profile" : "Student profile") : publicShell(body);
  }

  function requests() {
    const user = currentUser();
    const incoming = state.requests.filter(item => item.to === user.id && item.from !== user.id);
    const outgoing = state.requests.filter(item => item.from === user.id && item.to !== user.id);
    const list = (request, direction) => {
      const person = userById(direction === "incoming" ? request.from : request.to);
      return `<article class="card request-card">${avatar(person)}<div class="request-card-content"><h3>${esc(person?.name || "Student")} <span class="muted" style="font-weight:400">· ${direction === "incoming" ? "wants to swap skills with you" : "your exchange request"}</span></h3><p><strong>${esc(request.offering)}</strong> in exchange for <strong>${esc(request.learning)}</strong> · ${timeAgo(request.createdAt)}</p><div style="margin-top:7px"><a class="link-button" href="#/profile?id=${encodeURIComponent(person?.id || "")}">View student profile <i class="bi bi-arrow-up-right"></i></a></div></div>${request.status === "pending" ? direction === "incoming" ? `<div class="request-card-actions"><button class="btn btn-primary btn-sm" data-action="accept-request" data-request="${esc(request.id)}">Accept</button><button class="btn btn-outline btn-sm" data-action="reject-request" data-request="${esc(request.id)}">Decline</button></div>` : `<div class="request-card-actions"><button class="btn btn-outline btn-sm" data-action="cancel-request" data-request="${esc(request.id)}">Cancel request</button></div>` : `<div class="request-status"><span class="tag ${request.status === "accepted" ? "green" : request.status === "rejected" ? "gray" : "amber"}">${esc(request.status[0].toUpperCase() + request.status.slice(1))}</span></div>`}</article>`;
    };
    const items = (requestTab === "incoming" ? incoming : outgoing).slice().sort((a, b) => b.createdAt - a.createdAt);
    return shell("requests", `<div class="page-heading"><div><h1>Exchange requests</h1><p>Make a connection and find your next learning partner.</p></div><a class="btn btn-primary btn-sm" href="#/discover"><i class="bi bi-compass"></i> Discover students</a></div><div class="request-tabs"><button class="request-tab ${requestTab === "incoming" ? "active" : ""}" data-action="request-tab" data-tab="incoming">Received <span class="tag gray">${incoming.filter(item => item.status === "pending").length}</span></button><button class="request-tab ${requestTab === "outgoing" ? "active" : ""}" data-action="request-tab" data-tab="outgoing">Sent <span class="tag gray">${outgoing.filter(item => item.status === "pending").length}</span></button></div><div class="request-list">${items.length ? items.map(item => list(item, requestTab)).join("") : `<section class="card empty-state"><span class="empty-icon"><i class="bi bi-arrow-left-right"></i></span><h3>No ${requestTab === "incoming" ? "received" : "sent"} requests yet</h3><p>${requestTab === "incoming" ? "When someone wants to learn from you, their request will show up here." : "Found a student you’d like to learn with? Send them an exchange request."}</p>${requestTab === "outgoing" ? `<a class="btn btn-primary btn-sm" href="#/discover">Explore students <i class="bi bi-arrow-right"></i></a>` : ""}</section>`}</div>`, "Exchange requests");
  }

  function notifications() {
    const user = currentUser();
    const items = state.notifications.filter(item => item.userId === user.id).slice().sort((a, b) => b.createdAt - a.createdAt);
    const list = items.map(item => `<article class="notification-item ${item.read ? "" : "unread"}"><span class="stat-icon"><i class="bi ${item.kind === "request" ? "bi-arrow-left-right" : item.kind === "accepted" ? "bi-check2-circle" : "bi-stars"}"></i></span><div class="notification-copy"><p>${esc(item.text)}</p><small>${timeAgo(item.createdAt)}</small></div>${!item.read ? `<button data-action="read-notification" data-notification="${esc(item.id)}">Mark read</button>` : ""}</article>`).join("");
    return shell("notifications", `<div class="page-heading"><div><h1>Notifications</h1><p>Stay in the loop with your latest SkillSwap activity.</p></div>${items.some(item => !item.read) ? `<button class="btn btn-outline btn-sm" data-action="read-all">Mark all as read</button>` : ""}</div><section class="card notification-list">${list || `<div class="empty-state"><span class="empty-icon"><i class="bi bi-bell"></i></span><h3>You’re all caught up</h3><p>When someone connects with you, you’ll see it here.</p></div>`}</section>`, "Notifications");
  }

  function authPage(mode) {
    const isRegister = mode === "register";
    const fields = isRegister ? `<div class="field"><label for="auth-name">Your name</label><div class="input-wrap"><i class="bi bi-person"></i><input id="auth-name" name="name" autocomplete="name" placeholder="e.g. Maya Patel" required></div><span class="error-text" data-error="name"></span></div><div class="field"><label for="auth-college">College or university</label><div class="input-wrap"><i class="bi bi-mortarboard"></i><input id="auth-college" name="college" autocomplete="organization" placeholder="Where do you study?" required></div><span class="error-text" data-error="college"></span></div>` : "";
    return `<main class="auth-layout"><section class="auth-side"><a class="brand" href="#/"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><div class="auth-side-copy"><span class="eyebrow" style="color:#aaa5ff">Share Your Skills. Discover New Possibilities.</span><h1>Good things grow when we share them.</h1><p>Meet a community of curious students, trade what you know, and learn something new — together.</p></div><div class="auth-quote">“I came to learn a new skill. I left with a new friend and a lot more confidence.”<strong>— A SkillSwap student</strong></div></section><section class="auth-form-panel"><div class="auth-form"><a class="brand" href="#/" style="margin-bottom:36px"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><h2>${isRegister ? "Create your account" : "Welcome back"}</h2><p>${isRegister ? "A few details and you’re ready to find your learning people." : "Sign in and pick up where your curiosity left off."}</p><form class="auth-fields" data-form="${mode}" novalidate>${fields}<div class="field"><label for="auth-email">Student email</label><div class="input-wrap"><i class="bi bi-envelope"></i><input id="auth-email" name="email" type="email" autocomplete="email" placeholder="you@university.edu" required></div><span class="error-text" data-error="email"></span></div><div class="field"><label for="auth-password">Password</label><div class="password-control"><input id="auth-password" name="password" type="password" autocomplete="${isRegister ? "new-password" : "current-password"}" placeholder="${isRegister ? "At least 8 characters" : "Enter your password"}" required><button class="password-toggle" type="button" aria-label="Show password" data-action="toggle-password"><i class="bi bi-eye"></i></button></div><span class="error-text" data-error="password"></span></div>${isRegister ? `<div class="field"><label for="auth-major">What are you studying? <span class="muted">(optional)</span></label><div class="input-wrap"><i class="bi bi-book"></i><input id="auth-major" name="major" placeholder="e.g. Computer Science"></div></div>` : ""}<span class="error-text" data-error="form"></span><button class="btn btn-primary auth-submit" type="submit">${isRegister ? "Create my account" : "Log in"} <i class="bi bi-arrow-right"></i></button></form><div class="auth-switch">${isRegister ? `Already a member? <a href="#/login">Log in</a>` : `New to SkillSwap? <a href="#/register">Create an account</a>`}</div>${!isRegister ? `<div class="demo-note"><strong>Demo account</strong><br>maya@skillswap.demo &nbsp;·&nbsp; password: swap123</div>` : `<div class="demo-note">By joining, you agree to be kind, curious, and generous with what you know.</div>`}</div></section></main>`;
  }

  function editProfileModal(user) {
    const offered = user.offered.map(skill => `${skill.name}|${skill.category}|${skill.level}`).join("\n");
    const wanted = user.wanted.join(", ");
    const content = `<div class="modal-backdrop" data-action="backdrop-close"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title"><div class="modal-head"><div><h2 id="modal-title">Edit your profile</h2><p>Help students find the right skill to swap with you.</p></div><button class="modal-close" data-action="close-modal" aria-label="Close"><i class="bi bi-x-lg"></i></button></div><form class="modal-form" data-form="profile"><div class="row"><div class="field"><label for="edit-name">Full name</label><input id="edit-name" name="name" value="${esc(user.name)}" required></div><div class="field"><label for="edit-college">College or university</label><input id="edit-college" name="college" value="${esc(user.college || "")}" required></div></div><div class="row"><div class="field"><label for="edit-major">What are you studying?</label><input id="edit-major" name="major" value="${esc(user.major || "")}" placeholder="e.g. Computer Science"></div><div class="field"><label for="edit-location">Your location</label><input id="edit-location" name="location" value="${esc(user.location || "")}" placeholder="City, State"></div></div><div class="field"><label for="edit-bio">A little about you</label><textarea id="edit-bio" name="bio" maxlength="280" placeholder="Tell people what you enjoy learning or teaching...">${esc(user.bio || "")}</textarea></div><div class="field"><label for="edit-offered">Skills you can teach <span class="muted">(one per line: skill | category | level)</span></label><textarea id="edit-offered" name="offered" placeholder="Python | Technology | Intermediate\nFigma | Design | Beginner">${esc(offered)}</textarea></div><div class="field"><label for="edit-wanted">Skills you want to learn <span class="muted">(comma separated)</span></label><input id="edit-wanted" name="wanted" value="${esc(wanted)}" placeholder="Java, French, Photography"></div><div class="field"><label for="edit-availability">Availability</label><select id="edit-availability" name="availability">${["Flexible", "Weekday mornings", "Weekday afternoons", "Weekday evenings", "Weekends"].map(value => `<option ${user.availability === value ? "selected" : ""}>${value}</option>`).join("")}</select></div><div class="modal-actions"><button class="btn btn-outline btn-sm" type="button" data-action="close-modal">Cancel</button><button class="btn btn-primary btn-sm" type="submit">Save changes</button></div></form></section></div>`;
    document.body.insertAdjacentHTML("beforeend", content);
    document.getElementById("edit-name")?.focus();
  }

  function render() {
    const { page, params } = route();
    if (["dashboard", "requests", "notifications"].includes(page) && !currentUser()) {
      location.hash = "/login";
      return;
    }
    if (page === "profile" && !currentUser() && !params.has("id")) {
      location.hash = "/login";
      return;
    }
    if (["login", "register"].includes(page) && currentUser()) {
      location.hash = "/dashboard";
      return;
    }
    closeSidebar();
    if (page === "home" || page === "") app.innerHTML = landing();
    else if (page === "login" || page === "register") app.innerHTML = authPage(page);
    else if (page === "dashboard") app.innerHTML = dashboard();
    else if (page === "discover") app.innerHTML = discover(params);
    else if (page === "profile") app.innerHTML = profile(params);
    else if (page === "requests") app.innerHTML = requests();
    else if (page === "notifications") app.innerHTML = notifications();
    else app.innerHTML = currentUser() ? dashboard() : landing();
  }

  function timeAgo(timestamp) {
    const minutes = Math.max(1, Math.floor((Date.now() - timestamp) / 60000));
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    return `${days}d ago`;
  }

  function clearErrors(form) {
    form.querySelectorAll(".error-text").forEach(node => { node.textContent = ""; });
    form.querySelectorAll("[aria-invalid=true]").forEach(node => node.removeAttribute("aria-invalid"));
  }

  function showError(form, field, message) {
    const error = form.querySelector(`[data-error="${field}"]`);
    const input = form.elements.namedItem(field);
    if (error) error.textContent = message;
    if (input && "setAttribute" in input) input.setAttribute("aria-invalid", "true");
  }

  function submitAuth(form, mode) {
    clearErrors(form);
    const data = new FormData(form);
    const name = String(data.get("name") || "").trim();
    const email = String(data.get("email") || "").trim().toLowerCase();
    const password = String(data.get("password") || "");
    let valid = true;
    if (mode === "register" && name.length < 2) { showError(form, "name", "Please enter your name."); valid = false; }
    if (mode === "register" && !String(data.get("college") || "").trim()) { showError(form, "college", "Please add your college or university."); valid = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { showError(form, "email", "Enter a valid email address."); valid = false; }
    if (password.length < (mode === "register" ? 8 : 1)) { showError(form, "password", mode === "register" ? "Use at least 8 characters." : "Enter your password."); valid = false; }
    if (!valid) return;
    if (mode === "register") {
      if (state.users.some(user => user.email.toLowerCase() === email)) { showError(form, "email", "An account with this email already exists."); return; }
      const id = `student-${Date.now()}`;
      const user = { id, name, email, password, college: String(data.get("college")).trim(), major: String(data.get("major") || "").trim(), bio: "", offered: [], wanted: [], availability: "Flexible", location: "", color: "lavender" };
      state.users.push(user);
      state.session = id;
      state.notifications.push({ id: `n-${Date.now()}`, userId: id, kind: "tip", text: "Welcome to SkillSwap! Add your skills to help people find you.", createdAt: Date.now(), read: false });
      saveState();
      navigate("dashboard");
      toast("Welcome to SkillSwap! Your account is ready.");
      return;
    }
    const user = state.users.find(entry => entry.email.toLowerCase() === email && entry.password === password);
    if (!user) { showError(form, "form", "We couldn’t find that account and password combination."); return; }
    state.session = user.id;
    saveState();
    navigate("dashboard");
    toast(`Welcome back, ${user.name.split(" ")[0]}!`);
  }

  function addNotification(userId, kind, text, requestId) {
    state.notifications.unshift({ id: `n-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`, userId, kind, text, requestId, createdAt: Date.now(), read: false });
  }

  function sendRequest(targetId) {
    const user = currentUser();
    const target = userById(targetId);
    if (!target || target.id === user.id) { toast("Choose another student to start a swap."); return; }
    const duplicate = state.requests.find(item => item.from === user.id && item.to === target.id && item.status === "pending");
    if (duplicate) { toast("You already have a pending request with this student."); return; }
    const offeredInReturn = user.offered.find(skill => target.wanted.some(wanted => wanted.toLowerCase() === skill.name.toLowerCase()));
    const skillToLearn = target.offered.find(skill => user.wanted.some(wanted => wanted.toLowerCase() === skill.name.toLowerCase()));
    const request = { id: `r-${Date.now()}`, from: user.id, to: target.id, offering: offeredInReturn?.name || user.offered[0]?.name || "a skill you can share", learning: skillToLearn?.name || target.offered[0]?.name || target.wanted[0] || "a new skill", status: "pending", createdAt: Date.now() };
    state.requests.unshift(request);
    addNotification(target.id, "request", `${user.name} sent you an exchange request.`, request.id);
    saveState();
    render();
    toast(`Exchange request sent to ${target.name}.`);
  }

  function changeRequest(id, status) {
    const request = state.requests.find(item => item.id === id);
    if (!request) return;
    request.status = status;
    const actor = currentUser();
    const other = userById(request.from === actor.id ? request.to : request.from);
    if (status === "accepted") addNotification(request.from, "accepted", `${actor.name} accepted your exchange request.`, request.id);
    if (status === "rejected") addNotification(request.from, "update", `${actor.name} declined the exchange request.`, request.id);
    if (status === "cancelled") addNotification(request.to, "update", `${actor.name} cancelled the exchange request.`, request.id);
    saveState();
    render();
    toast(status === "accepted" ? `You and ${other?.name || "your student"} are ready to swap.` : `Request ${status}.`);
  }

  function saveProfile(form) {
    const user = currentUser();
    const data = new FormData(form);
    const offered = String(data.get("offered") || "").split(/\r?\n/).map(line => line.trim()).filter(Boolean).map(line => {
      const [name, category = "Other", level = "Beginner"] = line.split("|").map(part => part.trim());
      return { name, category: CATEGORIES.includes(category) && category !== "All skills" ? category : "Other", level: level || "Beginner" };
    }).filter(skill => skill.name);
    Object.assign(user, {
      name: String(data.get("name")).trim(),
      college: String(data.get("college")).trim(),
      major: String(data.get("major") || "").trim(),
      location: String(data.get("location") || "").trim(),
      bio: String(data.get("bio") || "").trim(),
      offered,
      wanted: String(data.get("wanted") || "").split(",").map(skill => skill.trim()).filter(Boolean),
      availability: String(data.get("availability") || "Flexible")
    });
    saveState();
    document.querySelector(".modal-backdrop")?.remove();
    render();
    toast("Your profile has been updated.");
  }

  app.addEventListener("submit", event => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    const mode = form.dataset.form;
    if (mode === "landing-search") {
      event.preventDefault();
      discoverQuery = String(new FormData(form).get("search") || "").trim();
      location.hash = `/discover?search=${encodeURIComponent(discoverQuery)}`;
    } else if (mode === "login" || mode === "register") {
      event.preventDefault();
      submitAuth(form, mode);
    }
  });

  document.addEventListener("submit", event => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    if (form.dataset.form === "profile") {
      event.preventDefault();
      saveProfile(form);
    }
  });

  app.addEventListener("input", event => {
    if (event.target.id !== "discover-search") return;
    discoverQuery = event.target.value;
    const position = event.target.selectionStart;
    const focusSearch = true;
    app.innerHTML = discover(new URLSearchParams());
    const next = document.getElementById("discover-search");
    if (focusSearch && next) { next.focus(); next.setSelectionRange(position, position); }
  });

  document.addEventListener("click", event => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    const action = button.dataset.action;
    if (action === "menu") openSidebar();
    if (action === "logout") {
      state.session = null;
      saveState();
      location.hash = "/";
      toast("You’ve been logged out.");
    }
    if (action === "discover") navigate("discover");
    if (action === "edit-profile") editProfileModal(currentUser());
    if (action === "toggle-password") {
      const input = document.getElementById("auth-password");
      if (!input) return;
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      button.innerHTML = `<i class="bi bi-eye${reveal ? "-slash" : ""}"></i>`;
      button.setAttribute("aria-label", reveal ? "Hide password" : "Show password");
    }
    if (action === "category") {
      discoverCategory = button.dataset.category;
      app.innerHTML = discover(new URLSearchParams());
    }
    if (action === "clear-search") {
      discoverQuery = "";
      discoverCategory = "All skills";
      app.innerHTML = discover(new URLSearchParams());
    }
    if (action === "send-request") sendRequest(button.dataset.user);
    if (action === "request-tab") {
      requestTab = button.dataset.tab;
      render();
    }
    if (action === "accept-request") changeRequest(button.dataset.request, "accepted");
    if (action === "reject-request") changeRequest(button.dataset.request, "rejected");
    if (action === "cancel-request") changeRequest(button.dataset.request, "cancelled");
    if (action === "read-notification") {
      const item = state.notifications.find(notification => notification.id === button.dataset.notification);
      if (item) item.read = true;
      saveState();
      render();
    }
    if (action === "read-all") {
      state.notifications.filter(item => item.userId === currentUser().id).forEach(item => { item.read = true; });
      saveState();
      render();
      toast("All notifications marked as read.");
    }
    if (action === "close-modal") document.querySelector(".modal-backdrop")?.remove();
    if (action === "backdrop-close" && event.target === button) button.remove();
  });

  window.addEventListener("hashchange", render);
  window.addEventListener("storage", event => {
    if (event.key === STORE) {
      state = loadState();
      render();
    }
  });
  if (!location.hash) location.hash = currentUser() ? "/dashboard" : "/";
  render();
})();
