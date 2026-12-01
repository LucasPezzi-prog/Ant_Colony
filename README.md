
# Ant Colony Simulation

## Project Overview

This project was created for MCEN 1030 - CU Boulder.

The program simulates ant colony behavior using Python and
Pygame. Ants explore a randomly generated environment,
collect food and communicate through phermone trails.

The goal is to investigate whether pheromone communication
improves food collection efficiency.

## Requirements

- Python 3.14
- pygame-ce
- matplotlib
- numpy

Install the libraries using:

    py -V:3.14 -m pip install pygame-ce matplotlib numpy

## Running the Simulation

Run the following command in the project folder:

    py -V:3.14 Antfarm.py

The simulation includes a control panel where users:

- Adjust ant population and speed
- Turn pheromone communication on or off
- Pause and resume
- Reset the simulation
- Generate a new random map

## Experimental Data

The simulation automatically records results in
data/ant_data.csv every five seconds.

Our experiment compared food collection with pheromones
enabled and disabled across randomly generated maps.

## Generating Graphs

Run:

    py -V:3.14 make_plots.py

The script reads the experimental CSV and generates
two graphs inside the figures folder.

## File Organization

- Antfarm.py: Main ant simulation and control panel
- make_plots.py: Experimental analysis and graphs
- data/: Raw data and results summary
- figures/: Graphs generated from experimental data
- spec_history/: Project development records
