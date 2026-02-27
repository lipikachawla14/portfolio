// ========== Typing Effect ==========
const roles = [
  "Senior QA Automation Engineer",
  "Quality Engineering Lead",
  "Test Automation Architect",
  "AI-Powered Testing Advocate",
];

const typingEl = document.getElementById("typing-text");
let roleIndex = 0;
let charIndex = 0;
let isDeleting = false;

function typeEffect() {
  const currentRole = roles[roleIndex];

  if (!isDeleting) {
    typingEl.textContent = currentRole.substring(0, charIndex + 1);
    charIndex++;
    if (charIndex === currentRole.length) {
      isDeleting = true;
      setTimeout(typeEffect, 1800);
      return;
    }
    setTimeout(typeEffect, 60);
  } else {
    typingEl.textContent = currentRole.substring(0, charIndex - 1);
    charIndex--;
    if (charIndex === 0) {
      isDeleting = false;
      roleIndex = (roleIndex + 1) % roles.length;
      setTimeout(typeEffect, 400);
      return;
    }
    setTimeout(typeEffect, 35);
  }
}

typeEffect();

// ========== Navbar Scroll ==========
const navbar = document.querySelector(".navbar");

window.addEventListener("scroll", () => {
  navbar.classList.toggle("scrolled", window.scrollY > 50);
});

// ========== Mobile Menu ==========
const hamburger = document.querySelector(".hamburger");
const navLinks = document.querySelector(".nav-links");

hamburger.addEventListener("click", () => {
  hamburger.classList.toggle("open");
  navLinks.classList.toggle("open");
});

// Close menu on link click
navLinks.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => {
    hamburger.classList.remove("open");
    navLinks.classList.remove("open");
  });
});

// ========== Active Section Highlighting ==========
const sections = document.querySelectorAll(".section[id]");
const navItems = document.querySelectorAll(".nav-links a");

function highlightNav() {
  const scrollY = window.scrollY + 200;
  sections.forEach((section) => {
    const top = section.offsetTop;
    const height = section.offsetHeight;
    const id = section.getAttribute("id");
    if (scrollY >= top && scrollY < top + height) {
      navItems.forEach((a) => a.classList.remove("active"));
      const active = document.querySelector(`.nav-links a[href="#${id}"]`);
      if (active) active.classList.add("active");
    }
  });
}

window.addEventListener("scroll", highlightNav);

// ========== Scroll Animations (IntersectionObserver) ==========
const animatedEls = document.querySelectorAll(".fade-in, .slide-left, .slide-right");

const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
      }
    });
  },
  { threshold: 0.1 }
);

animatedEls.forEach((el) => observer.observe(el));

// ========== Counter Animation ==========
const counters = document.querySelectorAll(".stat-number");
let counterObserved = new Set();

const counterObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting && !counterObserved.has(entry.target)) {
        counterObserved.add(entry.target);
        animateCounter(entry.target);
      }
    });
  },
  { threshold: 0.5 }
);

counters.forEach((c) => counterObserver.observe(c));

function animateCounter(el) {
  const target = parseInt(el.getAttribute("data-target"), 10);
  const suffix = el.getAttribute("data-suffix") || "";
  const duration = 1500;
  const start = performance.now();

  function update(now) {
    const elapsed = now - start;
    const progress = Math.min(elapsed / duration, 1);
    // ease-out
    const eased = 1 - Math.pow(1 - progress, 3);
    const current = Math.floor(eased * target);
    el.textContent = current + suffix;
    if (progress < 1) requestAnimationFrame(update);
    else el.textContent = target + suffix;
  }

  requestAnimationFrame(update);
}

// ========== Parallax Hero ==========
const heroContent = document.querySelector(".hero-content");

window.addEventListener("scroll", () => {
  if (window.scrollY < window.innerHeight) {
    const offset = window.scrollY * 0.3;
    heroContent.style.transform = `translateY(${offset}px)`;
    heroContent.style.opacity = 1 - window.scrollY / window.innerHeight;
  }
});

// ========== Contact Form ==========
const contactForm = document.getElementById("contact-form");

contactForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const name = contactForm.querySelector('[name="name"]').value;
  const email = contactForm.querySelector('[name="email"]').value;
  const message = contactForm.querySelector('[name="message"]').value;
  const subject = encodeURIComponent(`Portfolio Contact from ${name}`);
  const body = encodeURIComponent(`From: ${name} (${email})\n\n${message}`);
  window.location.href = `mailto:lipika.chawla14@gmail.com?subject=${subject}&body=${body}`;
});
