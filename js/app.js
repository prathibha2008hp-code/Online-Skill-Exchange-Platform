(() => {
  "use strict";

  const API_BASE =
    window.SKILLSWAP_API_BASE ||
    (location.hostname === "localhost" || location.hostname === "127.0.0.1"
      ? `${location.protocol}//${location.hostname}:5000/api`
      : "/api");
  const TOKEN_KEY = "skillswap-jwt-token";
  const CATEGORIES = ["All skills", "Technology", "Design", "Languages", "Business", "Creative", "Other"];
  const ICONS = {
    Technology: "bi-code-slash",
    Design: "bi-palette",
    Languages: "bi-translate",
    Business: "bi-graph-up-arrow",
    Creative: "bi-camera",
    Other: "bi-stars"
  };

  const app = document.getElementById("app");
  const state = {
    user: null,
    unreadCount: 0,
    incomingPendingCount: 0,
    landingUsers: [],
    discoverUsers: [],
    discoverSkills: [],
    requests: { incoming: [], outgoing: [] },
    notifications: [],
    dashboard: null,
    viewedProfile: null
  };

  let requestTab = "incoming";
  let discoverQuery = "";
  let discoverCategory = "All skills";
  let renderSeq = 0;
  let searchDebounceTimer = null;

  function getToken() {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  }

  function setToken(token) {
    try {
      if (token) localStorage.setItem(TOKEN_KEY, token);
      else localStorage.removeItem(TOKEN_KEY);
    } catch (error) {
      console.error("SkillSwap could not update session token in localStorage.", error);
    }
  }

  class ApiError extends Error {
    constructor(status, message, fields = null) {
      super(message);
      this.status = status;
      this.fields = fields;
    }
  }

  async function apiRequest(path, { method = "GET", body, auth = true, handleUnauthorized = true } = {}) {
    const headers = {};
    if (body !== undefined) headers["Content-Type"] = "application/json";
    const token = getToken();
    if (auth && token) headers["Authorization"] = `Bearer ${token}`;

    const response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined
    });

    let data = {};
    try {
      data = await response.json();
    } catch {
      data = {};
    }

    if (response.status === 401 && handleUnauthorized && token) {
      setToken(null);
      state.user = null;
      state.unreadCount = 0;
      state.incomingPendingCount = 0;
      toast(data.error || "Your session expired. Please log in again.");
      if (route().page !== "login") navigate("login");
      throw new ApiError(401, data.error || "Unauthorized", data.fields || null);
    }

    if (!response.ok) {
      throw new ApiError(
        response.status,
        data.error || "Something went wrong. Please try again.",
        data.fields || null
      );
    }

    return data;
  }

  function currentUser() {
    return state.user;
  }

  function esc(value = "") {
    return String(value).replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  }

  function initials(name = "") {
    return name.trim().split(/\s+/).slice(0, 2).map(part => part[0] || "").join("").toUpperCase();
  }

  function avatar(user, size = "") {
    const color = user?.avatar_color || user?.color || "lavender";
    const photo = user?.photo_url || user?.photo;
    return `<span class="avatar ${size} ${esc(color)}" aria-label="${esc(user?.name || "Student")}">${photo ? `<img src="${esc(photo)}" alt="">` : esc(initials(user?.name || "Student"))}</span>`;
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
    return state.unreadCount || 0;
  }

  function shell(page, body, title) {
    const user = currentUser();
    const incoming = state.incomingPendingCount || 0;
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
    const people = state.landingUsers.slice(0, 3);
    const peopleMarkup = people.length
      ? people.map(person => `<article class="card student-card"><div class="student-top">${avatar(person)}<div><h3>${esc(person.name)}</h3><p>${esc(person.college || "Student member")}</p></div></div><div class="student-skills">${(person.offered_skills || []).slice(0, 2).map(skill => `<span class="tag">${esc(skill.name)}</span>`).join("")}</div></article>`).join("")
      : `<article class="card empty-state" style="grid-column:1/-1"><span class="empty-icon"><i class="bi bi-people"></i></span><h3>Be among the first students to share</h3><p>Create your profile, add a skill you can teach, and connect with peers.</p><a class="btn btn-primary btn-sm" href="#/register">Create an account</a></article>`;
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
      <section class="landing-section white"><div class="landing-container"><div class="section-head"><div><span class="eyebrow">Meet your community</span><h2 class="section-title" style="margin-top:8px">Students who love to share</h2></div><a class="link-button" href="#/discover">Meet everyone <i class="bi bi-arrow-right"></i></a></div><div class="student-grid">${peopleMarkup}</div></div></section>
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
    const dash = state.dashboard || {};
    const stats = dash.stats || {};
    const offered = user.offered_skills || [];
    const wanted = user.wanted_skills || [];
    const incoming = dash.incoming_requests || [];
    const incomingCount = stats.incoming_pending_count ?? incoming.length;
    const acceptedCount = stats.active_exchanges_count ?? 0;
    const profileScore =
      stats.profile_score ??
      Math.min(100, 25 + (user.bio ? 25 : 0) + (offered.length ? 25 : 0) + (wanted.length ? 15 : 0) + (user.photo_url ? 10 : 0));
    const activities = dash.recent_activity || [];
    const recs = dash.recommended_users || [];

    return shell("dashboard", `    <section class="greeting-banner"><div><span class="eyebrow">Your learning journey</span><h1>Good ${greeting()}, ${esc(user.name.split(" ")[0])} <i class="bi bi-stars" aria-hidden="true"></i></h1><p>Every new skill starts with a conversation. What will you explore today?</p></div><a class="btn btn-primary" href="#/discover">Find a skill partner <i class="bi bi-arrow-right"></i></a></section>
      <section class="stat-grid"><article class="card stat-card"><span class="stat-icon"><i class="bi bi-lightbulb"></i></span><div><strong>${stats.offered_count ?? offered.length}</strong><span>Skills you can share</span></div></article><article class="card stat-card"><span class="stat-icon"><i class="bi bi-book"></i></span><div><strong>${stats.wanted_count ?? wanted.length}</strong><span>Skills to discover</span></div></article><article class="card stat-card"><span class="stat-icon"><i class="bi bi-inbox"></i></span><div><strong>${incomingCount}</strong><span>Incoming requests</span></div></article><article class="card stat-card"><span class="stat-icon"><i class="bi bi-people"></i></span><div><strong>${acceptedCount}</strong><span>Active exchanges</span></div></article></section>
      <div class="dashboard-grid"><div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">Your skill profile</h2><p>A little more about you helps the right people find you.</p></div><a class="link-button" href="#/profile">Edit profile <i class="bi bi-arrow-right"></i></a></div><div class="profile-progress"><span class="muted" style="font-size:10px">Profile completion</span><div class="mini-progress"><span style="width:${profileScore}%"></span></div><strong style="font-size:11px">${profileScore}%</strong></div>${offered.slice(0, 3).map(skill => `<div class="skill-row"><span class="skill-symbol"><i class="bi ${ICONS[skill.category] || ICONS.Other}"></i></span><div class="skill-row-info"><strong>${esc(skill.name)}</strong><small>${esc(skill.proficiency_level)} · ${esc(skill.category)}</small></div><span class="tag green">Teaching</span></div>`).join("")}${offered.length === 0 ? `<div class="empty-state"><p>Add a skill you can share to get started.</p><button class="btn btn-primary btn-sm" data-action="edit-profile">Add your skills</button></div>` : ""}</section>
      <section class="card content-card"><div class="section-head"><div><h2 class="section-title">Recent activity</h2><p>Your latest community updates.</p></div><a class="link-button" href="#/notifications">View all</a></div>${activities.length ? activities.map(item => `<div class="activity-row"><span class="skill-symbol"><i class="bi ${item.kind === "request" ? "bi-arrow-left-right" : item.kind === "accepted" ? "bi-check2-circle" : "bi-stars"}"></i></span><div><p>${esc(item.message)}</p><small>${timeAgo(item.created_at)}</small></div></div>`).join("") : `<div class="empty-state"><p>Your recent updates will show up here.</p></div>`}</section></div>
      <div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">People to learn with</h2><p>Students sharing their skills.</p></div><a class="link-button" href="#/discover">See all</a></div>${recs.length ? recs.map(person => `<div class="recommend-card">${avatar(person, "sm")}<div class="recommend-info"><strong>${esc(person.name)}</strong><small>${esc(person.offered_skills?.[0]?.name || "New skills")} · ${esc(person.college || "Student")}</small></div><span class="percent">${person.match_score ?? 72}% match</span></div>`).join("") : `<div class="empty-state" style="padding:20px 10px"><p>More learning partners will appear as students join.</p></div>`}</section>
      <section class="card content-card"><div class="section-head"><div><h2 class="section-title">Exchange requests</h2><p>${incomingCount ? `${incomingCount} waiting for your reply` : "Keep an eye on your swaps."}</p></div><a class="link-button" href="#/requests">Manage</a></div>${incoming.slice(0, 2).length ? incoming.slice(0, 2).map(request => `<div class="recommend-card">${avatar(request.sender, "sm")}<div class="recommend-info"><strong>${esc(request.sender?.name || "Student")}</strong><small>Offers ${esc(request.offered_skill?.name || "")} for ${esc(request.requested_skill?.name || "")}</small></div><span class="tag amber">New</span></div>`).join("") : `<div class="empty-state" style="padding:20px 10px"><span class="empty-icon"><i class="bi bi-inbox"></i></span><h3>All caught up</h3><p>New learning requests will appear here.</p></div>`}<a class="btn btn-outline btn-sm" style="width:100%;margin-top:8px" href="#/requests">View all requests <i class="bi bi-arrow-right"></i></a></section>
      <section class="card content-card"><div class="section-head"><div><h2 class="section-title">Quick actions</h2></div></div><div style="display:grid;gap:8px"><a class="btn btn-soft btn-sm" href="#/discover"><i class="bi bi-search"></i> Discover a new skill</a><button class="btn btn-outline btn-sm" data-action="edit-profile"><i class="bi bi-pencil"></i> Update my profile</button><a class="btn btn-outline btn-sm" href="#/requests"><i class="bi bi-arrow-left-right"></i> Check my exchanges</a></div></section></div></div>`, "Overview");
  }

  function publicShell(body) {
    return `<header class="landing-nav"><a class="brand" href="#/"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><nav class="landing-links"><a href="#how-it-works">How it works</a><a href="#/discover">Explore skills</a></nav><div class="landing-actions"><a class="btn btn-outline" href="#/login">Log in</a><a class="btn btn-primary" href="#/register">Get started <i class="bi bi-arrow-up-right"></i></a></div></header><main class="page-content">${body}</main>`;
  }

  function discoverCardsMarkup(people, user) {
    if (!people.length) {
      return `<div class="card empty-state" style="grid-column:1/-1"><span class="empty-icon"><i class="bi bi-search"></i></span><h3>No matches just yet</h3><p>Try a different search or category. New students join the community all the time.</p><button class="btn btn-outline btn-sm" data-action="clear-search">Clear filters</button></div>`;
    }
    return people.map(person => `<article class="card discover-card"><div class="discover-card-head">${avatar(person)}<div class="discover-student"><h3>${esc(person.name)}</h3><p>${esc(person.college || "Student member")}</p><p>${esc(person.major || "General studies")}</p></div><span class="online-status" title="Available to connect"></span></div><p class="discover-bio">${esc(person.bio || "Ready to share and learn new skills.")}</p>${(person.offered_skills || []).slice(0, 2).map(skill => `<div class="offering" style="margin-bottom:7px"><small>Can teach · ${esc(skill.category)}</small><strong>${esc(skill.name)}</strong><span>${esc(skill.proficiency_level)} experience · ${esc(person.availability || "Flexible")}</span></div>`).join("")}<div class="wanted"><small>Hoping to learn</small>${(person.wanted_skills || []).slice(0, 3).map(skill => `<span class="tag">${esc(skill.name)}</span>`).join("") || `<span class="muted" style="font-size:10px">Open to suggestions</span>`}</div><div class="discover-actions"><a class="btn btn-outline btn-sm" href="#/profile?id=${encodeURIComponent(person.id)}">View profile</a>${user ? `<button class="btn btn-primary btn-sm" data-action="send-request" data-user="${esc(person.id)}"><i class="bi bi-arrow-left-right"></i> Request swap</button>` : `<a class="btn btn-primary btn-sm" href="#/register"><i class="bi bi-arrow-left-right"></i> Join to swap</a>`}</div></article>`).join("");
  }

  function discover() {
    const user = currentUser();
    const query = discoverQuery.trim();
    const people = state.discoverUsers || [];
    const chips = CATEGORIES.map(category => `<button class="filter-chip ${discoverCategory === category ? "active" : ""}" data-action="category" data-category="${esc(category)}">${esc(category)}</button>`).join("");
    const cards = discoverCardsMarkup(people, user);
    const body = `<div class="page-heading"><div><h1>Discover your next skill</h1><p>Find students who can teach what you’d love to learn.</p></div></div><div class="discover-tools"><div class="discover-search"><i class="bi bi-search"></i><input class="search-input" id="discover-search" type="search" placeholder="Search a skill, student, or college..." value="${esc(discoverQuery)}" aria-label="Search skills and students"></div><button class="btn btn-outline" data-action="clear-search"><i class="bi bi-arrow-counterclockwise"></i> Clear</button></div><div class="filter-chips">${chips}</div><p class="results-label" id="discover-results-label">${people.length} ${people.length === 1 ? "student" : "students"} to explore${query ? ` for “${esc(discoverQuery)}”` : ""}</p><div class="discover-grid" id="discover-grid">${cards}</div>`;
    if (user) return shell("discover", body, "Discover skills");
    return publicShell(body);
  }

  function profile(params = new URLSearchParams()) {
    const user = currentUser();
    const targetId = params.get("id");
    const viewed = targetId ? state.viewedProfile : user;
    if (!viewed) {
      const empty = `<section class="card empty-state"><h3>We couldn’t find that profile</h3><a class="btn btn-primary btn-sm" href="#/discover">Back to discover</a></section>`;
      return user ? shell("profile", empty, "Student profile") : publicShell(empty);
    }
    const own = user?.id === viewed.id;
    const offeredSkills = viewed.offered_skills || [];
    const wantedSkills = viewed.wanted_skills || [];
    const offered = offeredSkills.length ? offeredSkills.map(skill => `<div class="profile-skill"><div><strong>${esc(skill.name)}</strong><small>${esc(skill.category)} · ${esc(skill.proficiency_level)}</small></div><span class="tag green">Can teach</span></div>`).join("") : `<div class="empty-state"><p>No teaching skills added yet.</p></div>`;
    const wanted = wantedSkills.length ? wantedSkills.map(skill => `<span class="tag">${esc(skill.name)}</span>`).join("") : `<span class="muted" style="font-size:11px">No learning goals added yet.</span>`;
    const body = `<section class="card profile-hero"><div class="profile-cover"></div><div class="profile-main">${avatar(viewed, "lg")}<div class="profile-main-info"><h1>${esc(viewed.name)}</h1><p>${esc(viewed.major || "Student")} · ${esc(viewed.college || "College not added")}</p></div>${own ? `<button class="btn btn-outline btn-sm" data-action="edit-profile"><i class="bi bi-pencil"></i> Edit profile</button>` : user ? `<button class="btn btn-primary btn-sm" data-action="send-request" data-user="${esc(viewed.id)}"><i class="bi bi-arrow-left-right"></i> Request a swap</button>` : `<a class="btn btn-primary btn-sm" href="#/register">Join to request a swap</a>`}</div></section>
      <div class="profile-columns"><div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">A little about ${own ? "me" : esc(viewed.name.split(" ")[0])}</h2></div></div><p class="bio-copy">${esc(viewed.bio || "This student hasn’t added a bio yet.")}</p><div style="display:flex;gap:20px;flex-wrap:wrap;margin-top:18px;color:#737c90;font-size:10px"><span><i class="bi bi-geo-alt"></i> ${esc(viewed.location || "Location not added")}</span><span><i class="bi bi-clock"></i> ${esc(viewed.availability || "Availability flexible")}</span></div></section><section class="card content-card"><div class="section-head"><div><h2 class="section-title">Skills I can share</h2><p>Things I’d love to teach you.</p></div></div>${offered}</section></div><div class="stack"><section class="card content-card"><div class="section-head"><div><h2 class="section-title">Skills I want to learn</h2><p>Curiosity keeps us growing.</p></div></div><div class="student-skills">${wanted}</div></section><section class="card content-card"><h2 class="section-title">Learning preferences</h2><div class="profile-skill" style="margin-top:12px"><div><strong>Availability</strong><small>${esc(viewed.availability || "Flexible")}</small></div><i class="bi bi-calendar3 muted"></i></div><div class="profile-skill"><div><strong>Session style</strong><small>One-on-one, online or on campus</small></div><i class="bi bi-chat-dots muted"></i></div></section></div></div>`;
    return user ? shell("profile", body, own ? "My profile" : "Student profile") : publicShell(body);
  }

  function requests() {
    const incoming = state.requests.incoming || [];
    const outgoing = state.requests.outgoing || [];
    const list = (request, direction) => {
      const person = direction === "incoming" ? request.sender : request.receiver;
      return `<article class="card request-card">${avatar(person)}<div class="request-card-content"><h3>${esc(person?.name || "Student")} <span class="muted" style="font-weight:400">· ${direction === "incoming" ? "wants to swap skills with you" : "your exchange request"}</span></h3><p><strong>${esc(request.offered_skill?.name || "")}</strong> in exchange for <strong>${esc(request.requested_skill?.name || "")}</strong> · ${timeAgo(request.created_at)}</p><div style="margin-top:7px"><a class="link-button" href="#/profile?id=${encodeURIComponent(person?.id || "")}">View student profile <i class="bi bi-arrow-up-right"></i></a></div></div>${request.status === "pending" ? direction === "incoming" ? `<div class="request-card-actions"><button class="btn btn-primary btn-sm" data-action="accept-request" data-request="${esc(request.id)}">Accept</button><button class="btn btn-outline btn-sm" data-action="reject-request" data-request="${esc(request.id)}">Decline</button></div>` : `<div class="request-card-actions"><button class="btn btn-outline btn-sm" data-action="cancel-request" data-request="${esc(request.id)}">Cancel request</button></div>` : `<div class="request-status"><span class="tag ${request.status === "accepted" ? "green" : request.status === "rejected" ? "gray" : "amber"}">${esc(request.status[0].toUpperCase() + request.status.slice(1))}</span></div>`}</article>`;
    };
    const items = requestTab === "incoming" ? incoming : outgoing;
    return shell("requests", `<div class="page-heading"><div><h1>Exchange requests</h1><p>Make a connection and find your next learning partner.</p></div><a class="btn btn-primary btn-sm" href="#/discover"><i class="bi bi-compass"></i> Discover students</a></div><div class="request-tabs"><button class="request-tab ${requestTab === "incoming" ? "active" : ""}" data-action="request-tab" data-tab="incoming">Received <span class="tag gray">${incoming.filter(item => item.status === "pending").length}</span></button><button class="request-tab ${requestTab === "outgoing" ? "active" : ""}" data-action="request-tab" data-tab="outgoing">Sent <span class="tag gray">${outgoing.filter(item => item.status === "pending").length}</span></button></div><div class="request-list">${items.length ? items.map(item => list(item, requestTab)).join("") : `<section class="card empty-state"><span class="empty-icon"><i class="bi bi-arrow-left-right"></i></span><h3>No ${requestTab === "incoming" ? "received" : "sent"} requests yet</h3><p>${requestTab === "incoming" ? "When someone wants to learn from you, their request will show up here." : "Found a student you’d like to learn with? Send them an exchange request."}</p>${requestTab === "outgoing" ? `<a class="btn btn-primary btn-sm" href="#/discover">Explore students <i class="bi bi-arrow-right"></i></a>` : ""}</section>`}</div>`, "Exchange requests");
  }

  function notifications() {
    const items = state.notifications || [];
    const list = items.map(item => `<article class="notification-item ${item.is_read ? "" : "unread"}"><span class="stat-icon"><i class="bi ${item.kind === "request" ? "bi-arrow-left-right" : item.kind === "accepted" ? "bi-check2-circle" : "bi-stars"}"></i></span><div class="notification-copy"><p>${esc(item.message)}</p><small>${timeAgo(item.created_at)}</small></div>${!item.is_read ? `<button data-action="read-notification" data-notification="${esc(item.id)}">Mark read</button>` : ""}</article>`).join("");
    return shell("notifications", `<div class="page-heading"><div><h1>Notifications</h1><p>Stay in the loop with your latest SkillSwap activity.</p></div>${items.some(item => !item.is_read) ? `<button class="btn btn-outline btn-sm" data-action="read-all">Mark all as read</button>` : ""}</div><section class="card notification-list">${list || `<div class="empty-state"><span class="empty-icon"><i class="bi bi-bell"></i></span><h3>You’re all caught up</h3><p>When someone connects with you, you’ll see it here.</p></div>`}</section>`, "Notifications");
  }

  function authPage(mode) {
    const isRegister = mode === "register";
    const fields = isRegister ? `<div class="field"><label for="auth-name">Your name</label><div class="input-wrap"><i class="bi bi-person"></i><input id="auth-name" name="name" autocomplete="name" placeholder="e.g. Maya Patel" required></div><span class="error-text" data-error="name"></span></div><div class="field"><label for="auth-college">College or university</label><div class="input-wrap"><i class="bi bi-mortarboard"></i><input id="auth-college" name="college" autocomplete="organization" placeholder="Where do you study?" required></div><span class="error-text" data-error="college"></span></div>` : "";
    return `<main class="auth-layout"><section class="auth-side"><a class="brand" href="#/"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><div class="auth-side-copy"><span class="eyebrow" style="color:#aaa5ff">Share Your Skills. Discover New Possibilities.</span><h1>Good things grow when we share them.</h1><p>Meet a community of curious students, trade what you know, and learn something new — together.</p></div><div class="auth-quote">“I came to learn a new skill. I left with a new friend and a lot more confidence.”<strong>— A SkillSwap student</strong></div></section><section class="auth-form-panel"><div class="auth-form"><a class="brand" href="#/" style="margin-bottom:36px"><span class="brand-mark"><i class="bi bi-arrow-left-right"></i></span><span>Skill<em>Swap</em></span></a><h2>${isRegister ? "Create your account" : "Welcome back"}</h2><p>${isRegister ? "A few details and you’re ready to find your learning people." : "Sign in and pick up where your curiosity left off."}</p><form class="auth-fields" data-form="${mode}" novalidate>${fields}<div class="field"><label for="auth-email">Student email</label><div class="input-wrap"><i class="bi bi-envelope"></i><input id="auth-email" name="email" type="email" autocomplete="email" placeholder="you@university.edu" required></div><span class="error-text" data-error="email"></span></div><div class="field"><label for="auth-password">Password</label><div class="password-control"><input id="auth-password" name="password" type="password" autocomplete="${isRegister ? "new-password" : "current-password"}" placeholder="${isRegister ? "At least 8 characters" : "Enter your password"}" required><button class="password-toggle" type="button" aria-label="Show password" data-action="toggle-password"><i class="bi bi-eye"></i></button></div><span class="error-text" data-error="password"></span></div>${isRegister ? `<div class="field"><label for="auth-major">What are you studying? <span class="muted">(optional)</span></label><div class="input-wrap"><i class="bi bi-book"></i><input id="auth-major" name="major" placeholder="e.g. Computer Science"></div></div>` : ""}<span class="error-text" data-error="form"></span><button class="btn btn-primary auth-submit" type="submit">${isRegister ? "Create my account" : "Log in"} <i class="bi bi-arrow-right"></i></button></form><div class="auth-switch">${isRegister ? `Already a member? <a href="#/login">Log in</a>` : `New to SkillSwap? <a href="#/register">Create an account</a>`}</div>${!isRegister ? `<div class="demo-note"><strong>Student access</strong><br>Sign in with your SkillSwap email and password.</div>` : `<div class="demo-note">By joining, you agree to be kind, curious, and generous with what you know.</div>`}</div></section></main>`;
  }

  function editProfileModal(user) {
    const offered = (user.offered_skills || []).map(skill => `${skill.name} | ${skill.category} | ${skill.proficiency_level}`).join("\n");
    const wanted = (user.wanted_skills || []).map(skill => skill.name).join(", ");
    const content = `<div class="modal-backdrop" data-action="backdrop-close"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title"><div class="modal-head"><div><h2 id="modal-title">Edit your profile</h2><p>Help students find the right skill to swap with you.</p></div><button class="modal-close" data-action="close-modal" aria-label="Close"><i class="bi bi-x-lg"></i></button></div><form class="modal-form" data-form="profile"><div class="row"><div class="field"><label for="edit-name">Full name</label><input id="edit-name" name="name" value="${esc(user.name)}" required></div><div class="field"><label for="edit-college">College or university</label><input id="edit-college" name="college" value="${esc(user.college || "")}" required></div></div><div class="row"><div class="field"><label for="edit-major">What are you studying?</label><input id="edit-major" name="major" value="${esc(user.major || "")}" placeholder="e.g. Computer Science"></div><div class="field"><label for="edit-location">Your location</label><input id="edit-location" name="location" value="${esc(user.location || "")}" placeholder="City, State"></div></div><div class="field"><label for="edit-bio">A little about you</label><textarea id="edit-bio" name="bio" maxlength="280" placeholder="Tell people what you enjoy learning or teaching...">${esc(user.bio || "")}</textarea></div><div class="field"><label for="edit-offered">Skills you can teach <span class="muted">(one per line: skill | category | level)</span></label><textarea id="edit-offered" name="offered" placeholder="Python | Technology | Intermediate\nFigma | Design | Beginner">${esc(offered)}</textarea></div><div class="field"><label for="edit-wanted">Skills you want to learn <span class="muted">(comma separated)</span></label><input id="edit-wanted" name="wanted" value="${esc(wanted)}" placeholder="Java, French, Photography"></div><div class="field"><label for="edit-availability">Availability</label><select id="edit-availability" name="availability">${["Flexible", "Weekday mornings", "Weekday afternoons", "Weekday evenings", "Weekends"].map(value => `<option ${user.availability === value ? "selected" : ""}>${value}</option>`).join("")}</select></div><div class="modal-actions"><button class="btn btn-outline btn-sm" type="button" data-action="close-modal">Cancel</button><button class="btn btn-primary btn-sm" type="submit">Save changes</button></div></form></section></div>`;
    document.body.insertAdjacentHTML("beforeend", content);
    document.getElementById("edit-name")?.focus();
  }

  async function refreshBadgeCounts() {
    if (!currentUser()) return;
    try {
      const [reqData, noteData] = await Promise.all([
        apiRequest("/requests?status=pending"),
        apiRequest("/notifications?unread=true")
      ]);
      state.incomingPendingCount = (reqData.incoming || []).length;
      state.unreadCount = noteData.unread_count ?? (noteData.notifications || []).length;
    } catch {
      // Ignore transient badge refresh errors
    }
  }

  async function fetchDiscoverData() {
    const query = new URLSearchParams();
    if (discoverCategory && discoverCategory !== "All skills") query.set("category", discoverCategory);
    if (discoverQuery.trim()) query.set("search", discoverQuery.trim());
    const qs = query.toString();
    const [usersData, skillsData] = await Promise.all([
      apiRequest(`/users${qs ? `?${qs}` : ""}`),
      apiRequest("/skills", { auth: false })
    ]);
    state.discoverUsers = usersData.users || [];
    state.discoverSkills = skillsData.skills || [];
  }

  async function render() {
    const seq = ++renderSeq;
    const { page, params } = route();

    if (["how-it-works", "categories", "stories"].includes(page)) {
      if (!app.querySelector(".hero")) {
        try {
          const data = await apiRequest("/users", { auth: false });
          state.landingUsers = data.users || [];
        } catch {
          state.landingUsers = [];
        }
        if (seq !== renderSeq) return;
        app.innerHTML = landing();
      }
      document.getElementById(page)?.scrollIntoView({ behavior: "smooth" });
      return;
    }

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

    try {
      if (page === "home" || page === "") {
        const data = await apiRequest("/users", { auth: false });
        if (seq !== renderSeq) return;
        state.landingUsers = data.users || [];
        app.innerHTML = landing();
      } else if (page === "login" || page === "register") {
        app.innerHTML = authPage(page);
      } else if (page === "dashboard") {
        const dash = await apiRequest("/dashboard");
        if (seq !== renderSeq) return;
        state.dashboard = dash;
        state.user = dash.user;
        state.incomingPendingCount = dash.stats?.incoming_pending_count ?? 0;
        state.unreadCount = dash.stats?.unread_notifications_count ?? 0;
        app.innerHTML = dashboard();
      } else if (page === "discover") {
        if (params.get("category")) discoverCategory = params.get("category");
        if (params.has("search")) discoverQuery = params.get("search");
        await Promise.all([fetchDiscoverData(), refreshBadgeCounts()]);
        if (seq !== renderSeq) return;
        app.innerHTML = discover();
      } else if (page === "profile") {
        const targetId = params.get("id");
        if (targetId && String(currentUser()?.id) !== String(targetId)) {
          try {
            const [res] = await Promise.all([
              apiRequest(`/users/${encodeURIComponent(targetId)}`, { auth: false }),
              refreshBadgeCounts()
            ]);
            state.viewedProfile = res.user;
          } catch {
            state.viewedProfile = null;
          }
        } else {
          const [res] = await Promise.all([apiRequest("/users/me"), refreshBadgeCounts()]);
          state.user = res.user;
          state.viewedProfile = res.user;
        }
        if (seq !== renderSeq) return;
        app.innerHTML = profile(params);
      } else if (page === "requests") {
        const [reqData, noteData] = await Promise.all([
          apiRequest("/requests"),
          apiRequest("/notifications?unread=true")
        ]);
        if (seq !== renderSeq) return;
        state.requests = { incoming: reqData.incoming || [], outgoing: reqData.outgoing || [] };
        state.incomingPendingCount = state.requests.incoming.filter(item => item.status === "pending").length;
        state.unreadCount = noteData.unread_count ?? 0;
        app.innerHTML = requests();
      } else if (page === "notifications") {
        const [noteData, reqData] = await Promise.all([
          apiRequest("/notifications"),
          apiRequest("/requests?status=pending")
        ]);
        if (seq !== renderSeq) return;
        state.notifications = noteData.notifications || [];
        state.unreadCount = noteData.unread_count ?? 0;
        state.incomingPendingCount = (reqData.incoming || []).length;
        app.innerHTML = notifications();
      } else if (currentUser()) {
        location.hash = "/dashboard";
      } else {
        const data = await apiRequest("/users", { auth: false });
        if (seq !== renderSeq) return;
        state.landingUsers = data.users || [];
        app.innerHTML = landing();
      }
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return;
      console.error("SkillSwap render error:", error);
      toast(error.message || "Could not load this view.");
    }
  }

  function timeAgo(timestamp) {
    const epoch = typeof timestamp === "number" ? timestamp : Date.parse(timestamp);
    if (!Number.isFinite(epoch)) return "just now";
    const minutes = Math.max(1, Math.floor((Date.now() - epoch) / 60000));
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

  async function submitAuth(form, mode) {
    clearErrors(form);
    const data = new FormData(form);
    const name = String(data.get("name") || "").trim();
    const college = String(data.get("college") || "").trim();
    const major = String(data.get("major") || "").trim();
    const email = String(data.get("email") || "").trim().toLowerCase();
    const password = String(data.get("password") || "");
    let valid = true;
    if (mode === "register" && name.length < 2) { showError(form, "name", "Please enter your name."); valid = false; }
    if (mode === "register" && !college) { showError(form, "college", "Please add your college or university."); valid = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { showError(form, "email", "Enter a valid email address."); valid = false; }
    if (password.length < (mode === "register" ? 8 : 1)) { showError(form, "password", mode === "register" ? "Use at least 8 characters." : "Enter your password."); valid = false; }
    if (!valid) return;

    try {
      if (mode === "register") {
        await apiRequest("/auth/register", {
          method: "POST",
          auth: false,
          handleUnauthorized: false,
          body: { name, email, password, college, major }
        });
      }

      const loginData = await apiRequest("/auth/login", {
        method: "POST",
        auth: false,
        handleUnauthorized: false,
        body: { email, password }
      });

      setToken(loginData.access_token);
      const meData = await apiRequest("/users/me");
      state.user = meData.user;
      navigate("dashboard");
      toast(
        mode === "register"
          ? "Welcome to SkillSwap! Your account is ready."
          : `Welcome back, ${state.user.name.split(" ")[0]}!`
      );
    } catch (error) {
      if (error instanceof ApiError) {
        if (error.fields) {
          Object.entries(error.fields).forEach(([field, msg]) => {
            showError(form, field === "_form" ? "form" : field, msg);
          });
        } else if (error.status === 409) {
          showError(form, "email", error.message);
        } else {
          showError(form, "form", error.message);
        }
        return;
      }
      showError(form, "form", "Unable to reach the SkillSwap server.");
    }
  }

  async function sendRequest(targetId) {
    const user = currentUser();
    if (!user) { navigate("login"); return; }
    if (String(targetId) === String(user.id)) {
      toast("Choose another student to start a swap.");
      return;
    }

    try {
      const [meRes, targetRes] = await Promise.all([
        apiRequest("/users/me"),
        apiRequest(`/users/${encodeURIComponent(targetId)}`, { auth: false })
      ]);
      state.user = meRes.user;
      const target = targetRes.user;
      const myOffered = state.user.offered_skills || [];
      const myWanted = state.user.wanted_skills || [];
      const targetOffered = target.offered_skills || [];
      const targetWanted = target.wanted_skills || [];

      if (!myOffered.length) {
        toast("Add at least one offered skill to your profile before requesting a swap.");
        return;
      }
      if (!targetOffered.length) {
        toast(`${target.name} hasn't added any teaching skills yet.`);
        return;
      }

      const offeredMatch = myOffered.find(skill =>
        targetWanted.some(wanted => wanted.name.toLowerCase() === skill.name.toLowerCase())
      );
      const requestedMatch = targetOffered.find(skill =>
        myWanted.some(wanted => wanted.name.toLowerCase() === skill.name.toLowerCase())
      );

      const offeredSkill = offeredMatch || myOffered[0];
      const requestedSkill = requestedMatch || targetOffered[0];

      await apiRequest("/requests", {
        method: "POST",
        body: {
          receiver_id: target.id,
          offered_skill_id: offeredSkill.skill_id,
          requested_skill_id: requestedSkill.skill_id
        }
      });

      toast(`Exchange request sent to ${target.name}.`);
      await render();
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        toast("You already have a pending request with this student.");
        return;
      }
      toast(error.message || "Could not send exchange request.");
    }
  }

  async function changeRequest(id, status) {
    try {
      const res = await apiRequest(`/requests/${encodeURIComponent(id)}`, {
        method: "PATCH",
        body: { status }
      });
      const req = res.request;
      const otherName = req.sender_id === currentUser()?.id ? req.receiver?.name : req.sender?.name;
      toast(status === "accepted" ? `You and ${otherName || "your student"} are ready to swap.` : `Request ${status}.`);
      await render();
    } catch (error) {
      toast(error.message || "Could not update request.");
    }
  }

  async function saveProfile(form) {
    const data = new FormData(form);
    const parsedOffered = String(data.get("offered") || "")
      .split(/\r?\n/)
      .map(line => line.trim())
      .filter(Boolean)
      .map(line => {
        const [name, category = "Other", level = "Beginner"] = line.split("|").map(part => part.trim());
        const validCategory = CATEGORIES.includes(category) && category !== "All skills" ? category : "Other";
        const validLevel = ["Beginner", "Intermediate", "Advanced", "Native"].includes(level) ? level : "Beginner";
        return { name, category: validCategory, proficiency_level: validLevel };
      })
      .filter(skill => skill.name);

    const parsedWanted = String(data.get("wanted") || "")
      .split(",")
      .map(skill => skill.trim())
      .filter(Boolean);

    try {
      await apiRequest("/users/me", {
        method: "PUT",
        body: {
          name: String(data.get("name") || "").trim(),
          college: String(data.get("college") || "").trim(),
          major: String(data.get("major") || "").trim(),
          location: String(data.get("location") || "").trim(),
          bio: String(data.get("bio") || "").trim(),
          availability: String(data.get("availability") || "Flexible")
        }
      });

      const currentSkills = await apiRequest("/users/me/skills");
      const existingOffered = currentSkills.offered || [];
      const existingWanted = currentSkills.wanted || [];

      const desiredOfferedMap = new Map();
      parsedOffered.forEach(item => {
        const key = item.name.toLowerCase();
        if (!desiredOfferedMap.has(key)) desiredOfferedMap.set(key, item);
      });

      for (const existing of existingOffered) {
        const target = desiredOfferedMap.get(existing.name.toLowerCase());
        if (
          !target ||
          target.proficiency_level !== existing.proficiency_level ||
          target.category !== existing.category
        ) {
          await apiRequest(`/users/me/skills/offered/${encodeURIComponent(existing.id)}`, {
            method: "DELETE"
          });
        } else {
          desiredOfferedMap.delete(existing.name.toLowerCase());
        }
      }

      for (const item of desiredOfferedMap.values()) {
        await apiRequest("/users/me/skills/offered", {
          method: "POST",
          body: item
        });
      }

      const desiredWantedMap = new Map();
      parsedWanted.forEach(name => {
        const key = name.toLowerCase();
        if (!desiredWantedMap.has(key)) desiredWantedMap.set(key, name);
      });

      for (const existing of existingWanted) {
        if (!desiredWantedMap.has(existing.name.toLowerCase())) {
          await apiRequest(`/users/me/skills/wanted/${encodeURIComponent(existing.id)}`, {
            method: "DELETE"
          });
        } else {
          desiredWantedMap.delete(existing.name.toLowerCase());
        }
      }

      for (const name of desiredWantedMap.values()) {
        await apiRequest("/users/me/skills/wanted", {
          method: "POST",
          body: { name }
        });
      }

      const refreshed = await apiRequest("/users/me");
      state.user = refreshed.user;
      document.querySelector(".modal-backdrop")?.remove();
      toast("Your profile has been updated.");
      await render();
    } catch (error) {
      toast(error.message || "Could not update profile.");
    }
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
    window.clearTimeout(searchDebounceTimer);
    searchDebounceTimer = window.setTimeout(async () => {
      try {
        await fetchDiscoverData();
        const grid = document.getElementById("discover-grid");
        const label = document.getElementById("discover-results-label");
        const people = state.discoverUsers || [];
        const query = discoverQuery.trim();
        if (label) {
          label.textContent = `${people.length} ${people.length === 1 ? "student" : "students"} to explore${query ? ` for “${discoverQuery}”` : ""}`;
        }
        if (grid) {
          grid.innerHTML = discoverCardsMarkup(people, currentUser());
        }
      } catch (error) {
        console.error("Search error:", error);
      }
    }, 220);
  });

  document.addEventListener("click", async event => {
    const button = event.target.closest("[data-action]");
    if (!button) return;
    const action = button.dataset.action;

    if (action === "menu") openSidebar();
    if (action === "logout") {
      try {
        if (getToken()) {
          await apiRequest("/auth/logout", { method: "POST", handleUnauthorized: false });
        }
      } catch {
        // Proceed clearing local session even if token already expired
      }
      setToken(null);
      state.user = null;
      state.unreadCount = 0;
      state.incomingPendingCount = 0;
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
      if (location.hash.includes("?")) location.hash = "/discover";
      else await render();
    }
    if (action === "clear-search") {
      discoverQuery = "";
      discoverCategory = "All skills";
      if (location.hash.includes("?")) location.hash = "/discover";
      else await render();
    }
    if (action === "send-request") await sendRequest(button.dataset.user);
    if (action === "request-tab") {
      requestTab = button.dataset.tab;
      app.innerHTML = requests();
    }
    if (action === "accept-request") await changeRequest(button.dataset.request, "accepted");
    if (action === "reject-request") await changeRequest(button.dataset.request, "rejected");
    if (action === "cancel-request") await changeRequest(button.dataset.request, "cancelled");
    if (action === "read-notification") {
      try {
        await apiRequest(`/notifications/${encodeURIComponent(button.dataset.notification)}/read`, {
          method: "PATCH"
        });
        await render();
      } catch (error) {
        toast(error.message || "Could not update notification.");
      }
    }
    if (action === "read-all") {
      try {
        await apiRequest("/notifications/read-all", { method: "PATCH" });
        toast("All notifications marked as read.");
        await render();
      } catch (error) {
        toast(error.message || "Could not update notifications.");
      }
    }
    if (action === "close-modal") document.querySelector(".modal-backdrop")?.remove();
    if (action === "backdrop-close" && event.target === button) button.remove();
  });

  window.addEventListener("hashchange", render);
  window.addEventListener("storage", event => {
    if (event.key === TOKEN_KEY) {
      init();
    }
  });

  async function init() {
    const token = getToken();
    if (token) {
      try {
        await apiRequest("/auth/me", { handleUnauthorized: false });
        const me = await apiRequest("/users/me", { handleUnauthorized: false });
        state.user = me.user;
      } catch {
        setToken(null);
        state.user = null;
      }
    } else {
      state.user = null;
    }

    if (!location.hash) {
      location.hash = currentUser() ? "/dashboard" : "/";
    }
    await render();
  }

  init();
})();
