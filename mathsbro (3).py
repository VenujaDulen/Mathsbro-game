import tkinter as tk
import random
import time
import threading

BG      = "#f4f3ff"
PRIMARY = "#534AB7"
DARK    = "#26215C"
MUTED   = "#888888"
CARD    = "#ffffff"

OP_COLORS = {
    '+': ("#EAF3DE", "#27500A", "Addition"),
    '-': ("#E6F1FB", "#0C447C", "Subtraction"),
    '*': ("#FAEEDA", "#633806", "Multiplication"),
    '/': ("#FBEAF0", "#72243E", "Division"),
}

TOTAL  = 10
TIMES  = {'easy': 10, 'medium': 12, 'hard': 15}
OPS    = {'easy': ['+','-'], 'medium': ['+','-','*'], 'hard': ['+','-','*','/']}
RANGES = {'easy': (1,12), 'medium': (1,25), 'hard': (2,20)}

def gen_question(level):
    op = random.choice(OPS[level])
    lo, hi = RANGES[level]
    a, b = random.randint(lo,hi), random.randint(lo,hi)
    if op == '+':
        return f"{a} + {b} = ?", a+b, op
    if op == '-':
        if a < b: a,b = b,a
        return f"{a} − {b} = ?", a-b, op
    if op == '*':
        b = random.randint(2, 12 if level=='hard' else 9)
        return f"{a} × {b} = ?", a*b, op
    b = random.randint(2,9); prod = a*b
    return f"{prod} ÷ {b} = ?", prod//b, op

class Mathsbro(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🧮 Mathsbro")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.geometry("460x620")
        self.level = 'easy'
        self.score = self.qnum = self.streak = self.correct = 0
        self.answer = 0
        self._timer_running = False
        self._build()
        self._show('start')

    def _build(self):
        # ── Header ──
        tk.Label(self, text="🧮 Mathsbro", bg=BG,
                 font=("Segoe UI",28,"bold"), fg=DARK).pack(pady=(24,2))
        tk.Label(self, text="Mental Maths Challenge", bg=BG,
                 font=("Segoe UI",12), fg=MUTED).pack(pady=(0,16))

        # ── Stats ──
        sf = tk.Frame(self, bg=BG); sf.pack(fill='x', padx=20, pady=(0,14))
        self.s_score  = self._stat(sf, "0",    "Score")
        self.s_qnum   = self._stat(sf, "0/10", "Question")
        self.s_streak = self._stat(sf, "0",    "Streak 🔥")

        # ── Level buttons ──
        lf = tk.Frame(self, bg=BG); lf.pack(pady=(0,16))
        self._lvl_btns = {}
        for lvl in ('Easy','Medium','Hard'):
            b = tk.Button(lf, text=lvl, relief='flat', bd=0,
                          padx=18, pady=7, font=("Segoe UI",11,"bold"),
                          cursor='hand2', highlightthickness=1,
                          command=lambda l=lvl.lower(): self._set_level(l))
            b.pack(side='left', padx=4)
            self._lvl_btns[lvl.lower()] = b
        self._set_level('easy')

        # ── Question card ──
        self.card = tk.Frame(self, bg="#ededfa", bd=0)
        self.card.pack(fill='x', padx=20, pady=(0,8))
        self.op_lbl = tk.Label(self.card, text="", font=("Segoe UI",10,"bold"),
                               padx=12, pady=4)
        self.op_lbl.pack(pady=(18,6))
        self.q_lbl = tk.Label(self.card, text="", bg="#ededfa", fg=DARK,
                              font=("Segoe UI",38,"bold"))
        self.q_lbl.pack(pady=(0,8))
        self.timer_cv = tk.Canvas(self.card, height=8, bg="#d0cef5",
                                  highlightthickness=0)
        self.timer_cv.pack(fill='x', padx=20, pady=(0,18))
        self.timer_rect = self.timer_cv.create_rectangle(0,0,0,8,
                          fill=PRIMARY, outline='')

        # ── Feedback ──
        self.fb_lbl = tk.Label(self, text="", bg=BG,
                               font=("Segoe UI",13,"bold"), fg=DARK)
        self.fb_lbl.pack(pady=(0,6))

        # ── Choice buttons (Easy) ──
        self.choice_frame = tk.Frame(self, bg=BG)
        self.choice_frame.pack(fill='x', padx=20)
        self._cbtn = []
        for i in range(4):
            b = tk.Button(self.choice_frame, text="",
                          font=("Segoe UI",17,"bold"), bg=CARD, fg=DARK,
                          relief='flat', bd=0, pady=13, cursor='hand2',
                          highlightthickness=1, highlightbackground="#d0cef5")
            b.grid(row=i//2, column=i%2, padx=6, pady=5, sticky='nsew')
            self._cbtn.append(b)
        self.choice_frame.grid_columnconfigure(0, weight=1)
        self.choice_frame.grid_columnconfigure(1, weight=1)

        # ── Type answer (Medium/Hard) ──
        self.type_frame = tk.Frame(self, bg=BG)
        self.type_frame.pack(fill='x', padx=20)
        self.ans_var = tk.StringVar()
        self.entry = tk.Entry(self.type_frame, textvariable=self.ans_var,
                              font=("Segoe UI",22,"bold"), justify='center',
                              relief='flat', highlightthickness=1,
                              highlightbackground="#d0cef5", bg=CARD, fg=DARK)
        self.entry.pack(side='left', fill='x', expand=True, ipady=10)
        self.entry.bind('<Return>', lambda e: self._check_typed())
        tk.Button(self.type_frame, text="Go ➜", bg=PRIMARY, fg='white',
                  font=("Segoe UI",13,"bold"), relief='flat', bd=0,
                  padx=16, pady=10, cursor='hand2',
                  command=self._check_typed).pack(side='left', padx=(8,0))

        # ── Start screen ──
        self.start_frame = tk.Frame(self, bg=BG)
        tk.Label(self.start_frame, text="Pick a level and press Start!",
                 bg=BG, fg=MUTED, font=("Segoe UI",12)).pack(pady=(0,4))
        tk.Label(self.start_frame,
                 text="Easy: choose answer   |   Medium / Hard: type it in",
                 bg=BG, fg="#aaa", font=("Segoe UI",10)).pack(pady=(0,18))
        tk.Button(self.start_frame, text="▶  Start Game",
                  bg=PRIMARY, fg='white', font=("Segoe UI",15,"bold"),
                  relief='flat', bd=0, padx=28, pady=13, cursor='hand2',
                  command=self._start).pack()

        # ── Game-over screen ──
        self.go_frame = tk.Frame(self, bg=BG)
        tk.Label(self.go_frame, text="Final Score", bg=BG, fg=MUTED,
                 font=("Segoe UI",13)).pack(pady=(0,4))
        self.go_score = tk.Label(self.go_frame, text="0", bg=BG, fg=PRIMARY,
                                 font=("Segoe UI",58,"bold"))
        self.go_score.pack()
        self.go_msg = tk.Label(self.go_frame, text="", bg=BG, fg=MUTED,
                               font=("Segoe UI",12), wraplength=360,
                               justify='center')
        self.go_msg.pack(pady=(6,18))
        tk.Button(self.go_frame, text="🔄  Play Again",
                  bg=PRIMARY, fg='white', font=("Segoe UI",14,"bold"),
                  relief='flat', bd=0, padx=24, pady=12, cursor='hand2',
                  command=self._start).pack()

    # ── helpers ──────────────────────────────────────────────────────────────
    def _stat(self, parent, val, lbl):
        f = tk.Frame(parent, bg="#ededfa", padx=8, pady=8)
        f.pack(side='left', expand=True, fill='x', padx=4)
        v = tk.Label(f, text=val, bg="#ededfa", fg=DARK,
                     font=("Segoe UI",18,"bold")); v.pack()
        tk.Label(f, text=lbl, bg="#ededfa", fg=MUTED,
                 font=("Segoe UI",10)).pack()
        return v

    def _set_level(self, l):
        self.level = l
        for k, b in self._lvl_btns.items():
            if k == l:
                b.configure(bg=PRIMARY, fg='white',
                            highlightbackground=PRIMARY)
            else:
                b.configure(bg=BG, fg=PRIMARY,
                            highlightbackground='#d0cef5')

    def _show(self, screen):
        self.card.pack_forget()
        self.fb_lbl.pack_forget()
        self.choice_frame.pack_forget()
        self.type_frame.pack_forget()
        self.start_frame.pack_forget()
        self.go_frame.pack_forget()

        if screen == 'start':
            self.start_frame.pack(pady=16)
        elif screen == 'play':
            self.card.pack(fill='x', padx=20, pady=(0,8))
            self.fb_lbl.pack(pady=(0,6))
        elif screen == 'over':
            self.go_frame.pack(pady=24)

    # ── game flow ─────────────────────────────────────────────────────────────
    def _start(self):
        self.score = self.qnum = self.streak = self.correct = 0
        self._upd_stats()
        self._show('play')
        self._next()

    def _next(self):
        if self.qnum >= TOTAL:
            self._end(); return
        self.qnum += 1
        self._upd_stats()
        self.fb_lbl.configure(text="")

        q, self.answer, op = gen_question(self.level)
        bg, fg, label = OP_COLORS[op]
        self.op_lbl.configure(text=label, bg=bg, fg=fg)
        self.q_lbl.configure(text=q)

        self.choice_frame.pack_forget()
        self.type_frame.pack_forget()

        if self.level == 'easy':
            self.choice_frame.pack(fill='x', padx=20)
            wrongs = set()
            while len(wrongs) < 3:
                off = random.randint(-6,6)
                if off != 0: wrongs.add(self.answer + off)
            opts = [self.answer] + list(wrongs)
            random.shuffle(opts)
            for b, val in zip(self._cbtn, opts):
                b.configure(text=str(val), bg=CARD, fg=DARK, state='normal',
                            highlightbackground='#d0cef5',
                            command=lambda v=val, btn=b: self._check_choice(btn,v))
        else:
            self.type_frame.pack(fill='x', padx=20)
            self.ans_var.set("")
            self.entry.configure(state='normal',
                                 highlightbackground='#d0cef5')
            self.entry.focus()

        self._start_timer()

    def _start_timer(self):
        self._timer_running = False
        limit = TIMES[self.level]
        t0 = time.time()
        self._timer_running = True

        def tick():
            if not self._timer_running: return
            elapsed = time.time() - t0
            pct = max(0.0, 1.0 - elapsed/limit)
            w = self.timer_cv.winfo_width()
            col = "#E24B4A" if pct < 0.3 else ("#EF9F27" if pct < 0.6 else PRIMARY)
            self.timer_cv.coords(self.timer_rect, 0, 0, w*pct, 8)
            self.timer_cv.itemconfig(self.timer_rect, fill=col)
            if elapsed >= limit:
                self._timer_running = False
                self._time_up()
            else:
                self.after(60, tick)

        self.after(60, tick)

    def _time_up(self):
        self.streak = 0
        self._feedback(False, f"⏰ Time up!  Answer was {self.answer}")
        self._lock()
        self.after(1400, self._next)

    def _check_choice(self, btn, val):
        self._timer_running = False
        self._lock()
        if val == self.answer:
            btn.configure(bg="#EAF3DE", fg="#27500A",
                          highlightbackground="#639922")
            pts = self._pts()
            self.score += pts; self.correct += 1; self.streak += 1
            self._feedback(True, f"✅  Correct!  +{pts} pts")
        else:
            btn.configure(bg="#FCEBEB", fg="#A32D2D",
                          highlightbackground="#E24B4A")
            for b in self._cbtn:
                if b.cget('text') == str(self.answer):
                    b.configure(bg="#EAF3DE", fg="#27500A")
            self.streak = 0
            self._feedback(False, f"❌  Wrong!  Answer was {self.answer}")
        self._upd_stats()
        self.after(1200, self._next)

    def _check_typed(self):
        self._timer_running = False
        try: val = float(self.ans_var.get())
        except ValueError: return
        self.entry.configure(state='disabled')
        if val == self.answer:
            pts = self._pts()
            self.score += pts; self.correct += 1; self.streak += 1
            self._feedback(True, f"✅  Correct!  +{pts} pts")
        else:
            self.streak = 0
            self._feedback(False, f"❌  Wrong!  Answer was {self.answer}")
        self._upd_stats()
        self.after(1100, self._next)

    def _lock(self):
        for b in self._cbtn: b.configure(state='disabled')

    def _pts(self):
        base = {'easy':10,'medium':15,'hard':25}[self.level]
        return base + (5 if self.streak >= 3 else 0)

    def _feedback(self, ok, msg):
        self.fb_lbl.configure(text=msg,
                              fg="#3B6D11" if ok else "#A32D2D")

    def _upd_stats(self):
        self.s_score.configure(text=str(self.score))
        self.s_qnum.configure(text=f"{self.qnum}/{TOTAL}")
        self.s_streak.configure(
            text=str(self.streak) + (" 🔥" if self.streak >= 3 else ""))

    def _end(self):
        self._timer_running = False
        pct = round((self.correct/TOTAL)*100)
        msgs = [(100,"🏆 Perfect score! You're a genius!"),
                (80, "🌟 Excellent work!"),
                (60, "👍 Good effort! Keep it up!"),
                (0,  "💪 Keep practising, you'll get there!")]
        msg = next(m for t,m in msgs if pct >= t)
        self.go_score.configure(text=str(self.score))
        self.go_msg.configure(
            text=f"{self.correct}/{TOTAL} correct  ·  {pct}% accuracy\n{msg}")
        self._show('over')

if __name__ == "__main__":
    Mathsbro().mainloop()
