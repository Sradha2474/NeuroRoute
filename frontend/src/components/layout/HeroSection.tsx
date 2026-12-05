import { AnimatePresence, MotionConfig, motion, type Variants } from "framer-motion";
import { ArrowUpRight, Waypoints } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

interface HeroSectionProps {
  onStartQuery?: () => void;
}

const ACCENT_WORDS = ["precision", "efficiency", "reliability"];

const CAPABILITY_PILLARS = [
  "Dynamic DAG Routing",
  "Budget-Aware Execution",
  "Evidence Verification",
];

const NAV_LINKS = [
  { label: "Playground", href: "#playground-workspace" },
  { label: "Workflow", href: "#workflow-graph" },
  { label: "Benchmarks", to: "/benchmarks" },
  { label: "History", to: "/history" },
];

const navVariants: Variants = {
  hidden: { opacity: 0, y: -16, filter: "blur(6px)" },
  show: {
    opacity: 1,
    y: 0,
    filter: "blur(0px)",
    transition: { type: "spring", damping: 24, stiffness: 200, delay: 0.05 },
  },
};

const contentContainerVariants: Variants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.11, delayChildren: 0.2 },
  },
};

const itemVariants: Variants = {
  hidden: { opacity: 0, y: 18, filter: "blur(6px)" },
  show: {
    opacity: 1,
    y: 0,
    filter: "blur(0px)",
    transition: { type: "spring", damping: 24, stiffness: 130 },
  },
};

const titleLineVariants: Variants = {
  hidden: { opacity: 0, y: 30, filter: "blur(10px)" },
  show: {
    opacity: 1,
    y: 0,
    filter: "blur(0px)",
    transition: { type: "spring", damping: 26, stiffness: 100, mass: 1.05 },
  },
};

const lineDrawVariants: Variants = {
  hidden: { scaleX: 0, opacity: 0 },
  show: {
    scaleX: 1,
    opacity: 1,
    transition: { duration: 0.9, ease: [0.22, 1, 0.36, 1], delay: 0.55 },
  },
};

const STAR_SPECKS = [
  { left: "12%", top: "18%", delay: 0.2, duration: 3.6 },
  { left: "26%", top: "11%", delay: 1.1, duration: 4.2 },
  { left: "41%", top: "22%", delay: 0.6, duration: 3.1 },
  { left: "63%", top: "14%", delay: 1.7, duration: 4.5 },
  { left: "78%", top: "24%", delay: 0.9, duration: 3.8 },
  { left: "89%", top: "16%", delay: 2.1, duration: 4.0 },
  { left: "19%", top: "36%", delay: 1.4, duration: 3.4 },
  { left: "84%", top: "39%", delay: 0.4, duration: 4.1 },
];

export default function HeroSection({ onStartQuery }: HeroSectionProps) {
  const [wordIndex, setWordIndex] = useState(0);
  const [activePillar, setActivePillar] = useState(0);

  useEffect(() => {
    const wordTimer = setInterval(() => {
      setWordIndex((i) => (i + 1) % ACCENT_WORDS.length);
    }, 3000);
    const pillarTimer = setInterval(() => {
      setActivePillar((i) => (i + 1) % CAPABILITY_PILLARS.length);
    }, 2200);
    return () => {
      clearInterval(wordTimer);
      clearInterval(pillarTimer);
    };
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <section
        aria-label="NeuroRoute AI Overview"
        className="relative min-h-screen w-full overflow-hidden bg-black font-sans antialiased selection:bg-sky-400/30 selection:text-white"
      >
        {/* Background Image with subtle slow breathing drift */}
        <motion.div
          initial={{ opacity: 0, scale: 1.07 }}
          animate={{ opacity: 1, scale: [1, 1.028, 1] }}
          transition={{
            opacity: { duration: 1.4, ease: [0.22, 1, 0.36, 1] },
            scale: { duration: 22, ease: "easeInOut", repeat: Infinity },
          }}
          className="pointer-events-none absolute inset-0 z-0 will-change-transform select-none"
        >
          <img
            src="/bg-hero-38.avif"
            alt="Astronaut looking at a glowing planet"
            className="h-full w-full object-cover object-bottom"
          />
          <div className="absolute inset-0 bg-gradient-to-b from-black/65 via-black/30 to-transparent" />
        </motion.div>

        {/* Subtle twinkling starlight specks in upper cosmos */}
        <div className="pointer-events-none absolute inset-0 z-0 overflow-hidden">
          {STAR_SPECKS.map((star, idx) => (
            <motion.span
              key={idx}
              style={{ left: star.left, top: star.top }}
              animate={{ opacity: [0.15, 0.85, 0.15], scale: [0.85, 1.25, 0.85] }}
              transition={{
                duration: star.duration,
                delay: star.delay,
                repeat: Infinity,
                ease: "easeInOut",
              }}
              className="absolute size-1 rounded-full bg-sky-200 shadow-[0_0_6px_rgba(125,211,252,0.8)]"
            />
          ))}
        </div>

        <div className="relative z-10 flex min-h-screen flex-col">
          {/* Top Architectural Navigation Bar */}
          <motion.nav
            variants={navVariants}
            initial="hidden"
            animate="show"
            className="relative flex w-full items-center justify-between border-b border-white/10 bg-black/35 px-6 py-3.5 backdrop-blur-sm sm:px-10 lg:px-16"
          >
            <div className="flex items-center gap-2.5 text-white">
              <motion.div
                whileHover={{ rotate: 180 }}
                transition={{ type: "spring", stiffness: 260, damping: 18 }}
                className="flex size-7 items-center justify-center border border-sky-400/50 bg-sky-400/10"
              >
                <Waypoints className="size-4 text-sky-400" />
              </motion.div>
              <span className="font-mono text-xs font-semibold tracking-[0.18em] text-white uppercase sm:text-sm">
                NeuroRoute AI
              </span>
            </div>

            <div className="hidden items-center gap-7 md:flex">
              {NAV_LINKS.map((item) =>
                item.to ? (
                  <Link
                    key={item.label}
                    to={item.to}
                    className="font-mono text-[11px] font-medium tracking-[0.16em] text-zinc-400 uppercase transition-colors hover:text-white"
                  >
                    {item.label}
                  </Link>
                ) : (
                  <a
                    key={item.label}
                    href={item.href}
                    className="font-mono text-[11px] font-medium tracking-[0.16em] text-zinc-400 uppercase transition-colors hover:text-white"
                  >
                    {item.label}
                  </a>
                ),
              )}
            </div>

            <motion.button
              type="button"
              whileHover={{ y: -1 }}
              whileTap={{ scale: 0.97 }}
              onClick={onStartQuery}
              className="cursor-pointer bg-sky-400 px-5 py-2 font-mono text-[11px] font-semibold tracking-[0.16em] text-black uppercase transition-colors hover:bg-sky-300"
            >
              Get Started
            </motion.button>

            <motion.span
              aria-hidden="true"
              initial={{ opacity: 0, rotate: -90 }}
              animate={{ opacity: 1, rotate: 0 }}
              transition={{ duration: 0.7, delay: 0.35 }}
              className="pointer-events-none absolute -bottom-[7px] right-6 hidden font-mono text-xs leading-none text-white/30 sm:right-10 lg:right-16 lg:block"
            >
              +
            </motion.span>
          </motion.nav>

          {/* Centered Editorial Content */}
          <div className="flex flex-1 flex-col items-center justify-start px-6 text-center">
            <motion.div
              variants={contentContainerVariants}
              initial="hidden"
              animate="show"
              className="flex max-w-[820px] flex-col items-center pt-7 sm:pt-9 xl:pt-12"
            >
              {/* Sharp Monospace Eyebrow Box with live status dot */}
              <motion.div variants={itemVariants} className="will-change-transform">
                <div className="flex items-center gap-2.5 border border-white/15 bg-black/55 px-4 py-1.5 backdrop-blur-sm">
                  <motion.span
                    animate={{ opacity: [1, 0.35, 1], scale: [1, 1.3, 1] }}
                    transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
                    className="size-1.5 bg-sky-400 shadow-[0_0_8px_rgba(56,189,248,0.9)]"
                  />
                  <span className="font-mono text-[11px] font-medium tracking-[0.2em] text-sky-400 uppercase">
                    Adaptive AI Inference — Open Architecture
                  </span>
                </div>
              </motion.div>

              {/* Tight Geometric Headline with Cycling Accent Keyword */}
              <motion.h1 className="mt-5 text-[2.5rem] leading-[1.06] font-medium tracking-[-0.035em] text-white drop-shadow-[0_2px_20px_rgba(0,0,0,0.85)] sm:text-[3.5rem] md:text-[4.25rem] lg:text-[4.85rem]">
                <motion.span variants={titleLineVariants} className="block will-change-transform">
                  Intelligent Routing
                </motion.span>
                <motion.span
                  variants={titleLineVariants}
                  className="flex flex-wrap items-baseline justify-center gap-x-[0.26em] will-change-transform"
                >
                  <span>Built for</span>
                  <AnimatePresence mode="wait">
                    <motion.span
                      key={ACCENT_WORDS[wordIndex]}
                      initial={{ opacity: 0, y: 18, filter: "blur(8px)" }}
                      animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
                      exit={{ opacity: 0, y: -18, filter: "blur(8px)" }}
                      transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
                      className="inline-block text-sky-400 drop-shadow-[0_0_24px_rgba(56,189,248,0.45)]"
                    >
                      {ACCENT_WORDS[wordIndex]}
                    </motion.span>
                  </AnimatePresence>
                </motion.span>
              </motion.h1>

              {/* Monospace Technical Subtitle */}
              <motion.p
                variants={itemVariants}
                className="mt-4 max-w-[560px] font-mono text-xs leading-[1.75] font-normal text-zinc-300 drop-shadow-[0_1px_12px_rgba(0,0,0,0.95)] will-change-transform sm:text-[13.5px]"
              >
                Dynamically assemble LLM, RAG, calculator, and vision graphs per query — verified
                with deterministic checks within budget.
              </motion.p>

              {/* Sharp Rectangular Action Buttons with Shimmer CTA */}
              <motion.div
                variants={itemVariants}
                className="mt-7 flex w-full flex-col gap-3 will-change-transform sm:w-auto sm:flex-row"
              >
                <motion.button
                  type="button"
                  whileHover={{ y: -2 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={onStartQuery}
                  className="group relative flex min-h-[44px] cursor-pointer items-center justify-center gap-2 overflow-hidden bg-sky-400 px-6 py-2.5 font-mono text-xs font-semibold tracking-[0.1em] text-black uppercase transition-colors hover:bg-sky-300"
                >
                  <motion.span
                    aria-hidden="true"
                    animate={{ x: ["-130%", "230%"] }}
                    transition={{
                      duration: 1.6,
                      repeat: Infinity,
                      repeatDelay: 3.4,
                      ease: "easeInOut",
                    }}
                    className="pointer-events-none absolute inset-y-0 left-0 w-1/3 -skew-x-12 bg-gradient-to-r from-transparent via-white/45 to-transparent"
                  />
                  <span className="relative">Launch Playground</span>
                  <ArrowUpRight className="relative size-4 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                </motion.button>

                <motion.div whileHover={{ y: -2 }} whileTap={{ scale: 0.98 }}>
                  <Link
                    to="/benchmarks"
                    className="flex min-h-[44px] items-center justify-center border border-white/20 bg-black/60 px-6 py-2.5 font-mono text-xs font-medium tracking-[0.1em] text-white uppercase backdrop-blur-md transition-colors hover:border-sky-400/50 hover:bg-white/10"
                  >
                    Benchmark Arena
                  </Link>
                </motion.div>
              </motion.div>

              {/* Architectural Capability Boxes with Sequential Pipeline Pulse */}
              <motion.div
                variants={itemVariants}
                className="mt-7 flex w-full max-w-[680px] flex-col items-center gap-3 will-change-transform"
              >
                <div className="flex w-full items-center gap-4">
                  <motion.span
                    variants={lineDrawVariants}
                    className="h-px flex-1 origin-right bg-white/15"
                  />
                  <span className="font-mono text-[10px] tracking-[0.22em] text-zinc-400 uppercase">
                    Self-Optimizing Pipeline
                  </span>
                  <motion.span
                    variants={lineDrawVariants}
                    className="h-px flex-1 origin-left bg-white/15"
                  />
                </div>
                <div className="flex flex-wrap items-center justify-center gap-2.5">
                  {CAPABILITY_PILLARS.map((label, idx) => {
                    const isActive = idx === activePillar;
                    return (
                      <motion.div
                        key={label}
                        whileHover={{ y: -2 }}
                        animate={{
                          borderColor: isActive
                            ? "rgba(56, 189, 248, 0.55)"
                            : "rgba(255, 255, 255, 0.15)",
                          backgroundColor: isActive
                            ? "rgba(14, 165, 233, 0.14)"
                            : "rgba(0, 0, 0, 0.65)",
                        }}
                        transition={{ duration: 0.35 }}
                        className="flex items-center gap-2 border px-4 py-2 font-mono text-[11px] font-medium tracking-[0.14em] text-zinc-200 uppercase backdrop-blur-md"
                      >
                        <motion.span
                          animate={{
                            opacity: isActive ? 1 : 0.25,
                            scale: isActive ? 1.15 : 1,
                          }}
                          transition={{ duration: 0.3 }}
                          className="size-1.5 bg-sky-400"
                        />
                        {label}
                      </motion.div>
                    );
                  })}
                </div>
              </motion.div>
            </motion.div>
          </div>
        </div>
      </section>
    </MotionConfig>
  );
}
