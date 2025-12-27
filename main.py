
import sys
import random
import json
from PySide6.QtWidgets import QApplication, QMainWindow, QGraphicsScene, QGraphicsView, QGraphicsRectItem, QGraphicsEllipseItem, QLabel
from PySide6.QtGui import QColor, QBrush
from PySide6.QtCore import QRectF, Qt, QTimer
from deap import base, creator, tools

# Constants // idea: change constant so that theyre input by the user on the GUI instead of being set up on the code 
GRID_SIZE = 800
TILICHE_SIZE = 20
NUM_TILICHES = 50
NUM_MOVES = 20
MOVE_INTERVAL = 100  # in ms
MAX_MOVEMENTS = 2 
GENERATION = 0
MAX_GENERATIONS = 50
MUTATION_PB = 0.01

SZ_X_MIN, SZ_Y_MIN, SZ_X_MAX, SZ_Y_MAX = GRID_SIZE//2, GRID_SIZE//2, GRID_SIZE, GRID_SIZE  
SAFE_ZONE = QRectF()
SAFE_ZONE.setCoords(SZ_X_MIN, SZ_Y_MIN, SZ_X_MAX, SZ_Y_MAX)
BORDER = QRectF()
BORDER.setCoords(0, 0, GRID_SIZE, GRID_SIZE)



# DEAP Init
creator.create("FitnessBinary", base.Fitness, weights=(1.0,))
creator.create("Tiliche", list, fitness=creator.FitnessBinary)

toolbox = base.Toolbox()
toolbox.register("attr_pos", lambda: (random.randint(0, GRID_SIZE // TILICHE_SIZE - 1), random.randint(0, GRID_SIZE // TILICHE_SIZE - 1)))
toolbox.register("attr_color", lambda: QColor(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
toolbox.register("attr_move", lambda: random.choice(["up", "down", "left", "right"]))
toolbox.register("tiliche", tools.initCycle, creator.Tiliche, (toolbox.attr_pos, toolbox.attr_color, toolbox.attr_move, toolbox.attr_move), n=1)
toolbox.register("population", tools.initRepeat, list, toolbox.tiliche)

# GUI 
class GeneticAlgorithmVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Genetic Algorithm Visualizer")
        self.setGeometry(0, 0, GRID_SIZE + 200, GRID_SIZE)  # Increase width to accommodate labels
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene, self)
        self.view.setGeometry(0, 0, GRID_SIZE, GRID_SIZE)
        self.setCentralWidget(self.view)
        self.generation = 0  
        self.tiliches = toolbox.population(n=NUM_TILICHES)
        self.initUI()
        self.log_genomes()
        self.turn_index = 0  #to track NUM_MOVES
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_positions)
        self.timer.start(MOVE_INTERVAL)
        self.maxMovements = MAX_MOVEMENTS

        # Add labels for generation and turn counters
        self.generation_label = QLabel(self)
        self.generation_label.setGeometry(GRID_SIZE + 400, 10, 180, 30)
        self.generation_label.setText(f"Generation: {self.generation}")

        self.turn_label = QLabel(self)
        self.turn_label.setGeometry(GRID_SIZE + 400, 50, 180, 30)
        self.turn_label.setText(f"Turn: {self.turn_index}")

    def initUI(self):
        for i, tiliche in enumerate(self.tiliches):
            x, y = tiliche[0]
            color = tiliche[1]
            rect = QGraphicsRectItem(x * TILICHE_SIZE, y * TILICHE_SIZE, TILICHE_SIZE, TILICHE_SIZE)
            rect.setBrush(QBrush(color))
            self.scene.addItem(rect)
            tiliche.name = f"{i+1}gen{self.generation}"  
            tiliche.current_position = [x, y]  # Initialize current position
            tiliche.rect = rect  # Store the rectangle item for updating position
        self.draw_zones()

    def draw_zones(self):
        safe_zone_rect = QGraphicsRectItem(SAFE_ZONE)
        safe_zone_rect.setPen(QColor(Qt.red))
        self.scene.addItem(safe_zone_rect)

        border_rect = QGraphicsRectItem(BORDER)
        border_rect.setPen(QColor(Qt.black))
        self.scene.addItem(border_rect)

    def log_genomes(self):
        genomes = [{"name": tiliche.name, "position": tiliche[0], "color": tiliche[1].name(), "moves": tiliche[2:]} for tiliche in self.tiliches]
        with open("tiliches_log.json", "w") as f:
            json.dump(genomes, f, indent=4)

    def log_final_positions(self):
        final_positions = [{"name": tiliche.name, "final_position": tiliche.current_position, "fitness": tiliche.fitness.values[0]} for tiliche in self.tiliches]
        with open("final_positions.json", "w") as f:
            json.dump(final_positions, f, indent=4)

    def assign_fitness(self):
        for tiliche in self.tiliches:
            x, y = tiliche.current_position
            if SZ_X_MIN < x * TILICHE_SIZE < SZ_X_MAX and SZ_Y_MIN < y * TILICHE_SIZE < SZ_Y_MAX:
                tiliche.fitness.values = (1.0,)
            else:
                tiliche.fitness.values = (0.0,)

    def update_positions(self):
        if self.turn_index < NUM_MOVES:
            for tiliche in self.tiliches:
                self.move_tiliche(tiliche)
            self.turn_index += 1
            self.turn_label.setText(f"Turn: {self.turn_index}")  # Update turn counter
        else:
            self.timer.stop()
            self.assign_fitness()  # Assign fitness values based on final positions
            self.log_final_positions()
            if self.generation < MAX_GENERATIONS:
                self.generation += 1
                self.create_next_generation()
                self.turn_index = 0
                self.turn_label.setText(f"Turn: {self.turn_index}")  # Reset turn counter
                self.generation_label.setText(f"Generation: {self.generation}")  # Update generation counter
                self.timer.start(MOVE_INTERVAL)

    def move_tiliche(self, tiliche):
        for move_index in range(self.maxMovements):
            move = tiliche[2 + move_index]
            if move == "left":
                if tiliche.current_position[0] > 0:
                    tiliche.current_position[0] -= 1
            elif move == "right":
                if tiliche.current_position[0] < (GRID_SIZE // TILICHE_SIZE - 1):
                    tiliche.current_position[0] += 1
            elif move == "up":
                if tiliche.current_position[1] > 0:
                    tiliche.current_position[1] -= 1
            elif move == "down":
                if tiliche.current_position[1] < (GRID_SIZE // TILICHE_SIZE - 1):
                    tiliche.current_position[1] += 1
            # updates position
            tiliche.rect.setRect(tiliche.current_position[0] * TILICHE_SIZE, tiliche.current_position[1] * TILICHE_SIZE, TILICHE_SIZE, TILICHE_SIZE)

    def create_next_generation(self):
        self.scene.clear()
        parents = [tiliche for tiliche in self.tiliches if tiliche.fitness.values[0] == 1.0]
        new_tiliches = []
        for _ in range(NUM_TILICHES):
            parent1, parent2 = random.sample(parents, 2)
            color = random.choice([parent1[1], parent2[1]])
            move1 = random.choice([parent1[2], parent2[2]])
            move2 = random.choice([parent1[3], parent2[3]])
            if random.random() < MUTATION_PB:
                color = toolbox.attr_color()
            if random.random() < MUTATION_PB:
                move1 = toolbox.attr_move()
            if random.random() < MUTATION_PB:
                move2 = toolbox.attr_move()
            tiliche = creator.Tiliche([toolbox.attr_pos(), color, move1, move2])
            new_tiliches.append(tiliche)
        self.tiliches = new_tiliches
        self.initUI()
        self.log_genomes()

# Main 
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = GeneticAlgorithmVisualizer()
    window.show()
    sys.exit(app.exec())
    

