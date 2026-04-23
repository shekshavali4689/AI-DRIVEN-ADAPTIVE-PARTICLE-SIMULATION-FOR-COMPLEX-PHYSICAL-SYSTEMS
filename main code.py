# Colab-ready: gas-like behavior (no gravity), MB initialization, live temperature plot
import numpy as np, random
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.collections import LineCollection
from IPython.display import HTML

# ---------- PARAMETERS ----------
NUM_PARTICLES = 30
BOX_MIN, BOX_MAX = -10.0, 10.0
TRAIL_LEN = 25
DT = 0.05
FRAMES = 600
INTERVAL_MS = 30

# Thermostat / units
kB = 1.0            # use dimensionless units (kB = 1)
TARGET_T = 1.0      # set the target temperature (dimensionless)

# ---------- PARTICLE CLASS ----------
class Particle:
    def __init__(self):
        self.x = random.uniform(BOX_MIN+1, BOX_MAX-1)
        self.y = random.uniform(BOX_MIN+1, BOX_MAX-1)
        self.radius = random.uniform(0.2, 0.6)
        self.mass = self.radius**2            # mass ~ area (2D approximation)
        # Maxwell-Boltzmann init for vx, vy (2D). var(vx) = kB*T / m
        sigma = np.sqrt((kB * TARGET_T) / self.mass)
        self.vx = np.random.normal(0, sigma)
        self.vy = np.random.normal(0, sigma)
        self.color = (random.random(), random.random(), random.random())
        self.trail = []

    def move(self):
        self.x += self.vx * DT
        self.y += self.vy * DT

        # wall bounce + clamping
        if self.x - self.radius < BOX_MIN:
            self.x = BOX_MIN + self.radius
            self.vx *= -1
        elif self.x + self.radius > BOX_MAX:
            self.x = BOX_MAX - self.radius
            self.vx *= -1

        if self.y - self.radius < BOX_MIN:
            self.y = BOX_MIN + self.radius
            self.vy *= -1
        elif self.y + self.radius > BOX_MAX:
            self.y = BOX_MAX - self.radius
            self.vy *= -1

        # update trail
        self.trail.append((self.x, self.y))
        if len(self.trail) > TRAIL_LEN:
            self.trail.pop(0)

    def collide(self, other):
        dx = self.x - other.x
        dy = self.y - other.y
        dist = np.hypot(dx, dy)
        min_dist = self.radius + other.radius
        if dist == 0:
            return
        if dist < min_dist:
            nx, ny = dx/dist, dy/dist
            dvx, dvy = self.vx - other.vx, self.vy - other.vy
            rel = dvx*nx + dvy*ny
            if rel > 0:
                return
            # impulse J (2D elastic)
            J = (2 * rel) / (self.mass + other.mass)
            self.vx -= J * other.mass * nx
            self.vy -= J * other.mass * ny
            other.vx += J * self.mass * nx
            other.vy += J * self.mass * ny
            # positional correction
            overlap = (min_dist - dist) * 0.5 + 1e-6
            self.x += nx * overlap
            self.y += ny * overlap
            other.x -= nx * overlap
            other.y -= ny * overlap

# ---------- INIT ----------
particles = [Particle() for _ in range(NUM_PARTICLES)]

# ---------- FIGURE: left=animation, right=temperature ----------
fig = plt.figure(figsize=(10,5))
ax_sim = fig.add_subplot(1,2,1)
ax_T = fig.add_subplot(1,2,2)

ax_sim.set_xlim(BOX_MIN, BOX_MAX)
ax_sim.set_ylim(BOX_MIN, BOX_MAX)
ax_sim.set_aspect('equal')
ax_sim.set_title("Gas-like Particle Simulation (no gravity)")

# circle patches
circles = [plt.Circle((p.x, p.y), p.radius, color=p.color, alpha=0.9) for p in particles]
for c in circles:
    ax_sim.add_patch(c)

# trail collections
trail_collections = []
for p in particles:
    lc = LineCollection([], linewidths=1.2, capstyle='round', joinstyle='round')
    ax_sim.add_collection(lc)
    trail_collections.append(lc)

# Temperature plot setup
ax_T.set_xlim(0, FRAMES*DT)
ax_T.set_ylim(0, max(2*TARGET_T, 0.5))
ax_T.set_xlabel("time")
ax_T.set_ylabel("T (inst)")
ax_T.set_title("Instantaneous Temperature")
temp_line, = ax_T.plot([], [], lw=1.5, color='tab:red')
times = []
temps = []

# ---------- UPDATE FUNCTION ----------
def update(frame):
    # move + collisions
    for i, p in enumerate(particles):
        p.move()
        for j in range(i+1, NUM_PARTICLES):
            p.collide(particles[j])

    # update artists
    for i, p in enumerate(particles):
        circles[i].center = (p.x, p.y)
        if len(p.trail) >= 2:==
            pts = np.array(p.trail)
            segs = np.stack([pts[:-1], pts[1:]], axis=1)
            alphas = np.linspace(0.05, 0.9, len(segs))
            base = np.array(p.color + (1.0,))
            colors = np.tile(base, (len(segs), 1))
            colors[:, 3] = alphas
            trail_collections[i].set_segments(segs)
            trail_collections[i].set_color(colors)
        else:
            trail_collections[i].set_segments([])

    # compute instantaneous temperature (2D)
    KE_particles = np.array([0.5 * p.mass * (p.vx**2 + p.vy**2) for p in particles])
    T_inst = KE_particles.mean() / kB
    t = frame * DT
    times.append(t)
    temps.append(T_inst)

    # update temperature plot
    temp_line.set_data(times, temps)
    ax_T.set_xlim(0, max(10, t))
    y_max = max(max(temps)*1.2, TARGET_T*1.5)
    ax_T.set_ylim(0, max(1e-6, y_max))

    return circles + trail_collections + [temp_line]

ani = FuncAnimation(fig, update, frames=FRAMES, interval=INTERVAL_MS, blit=True)

# Display in Colab
HTML(ani.to_jshtml())
