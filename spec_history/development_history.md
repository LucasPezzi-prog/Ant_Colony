# Ant Colony Simulation - Development History

MCEN 1030 Final  
Development Period: November 17th to December 1st - 2026  
History Organized: December 1st - 2026

## Project Overview

Our project orginally was a ant simulation in python and would gradually change into a bigger simulation focused more on emergent behavior.  The goal was to see whether ants following simple instructions could develop more organized behavior as a group.

During the project, we made changes based on how the simulation performed and what we thought could be improved. AI was used to help develop and modify the code. We reviewed the results from the AI and made decisions about what features to include. This document summarizes the major changes throughout development. It was put together using our previous AI conversations and development history in our code

## November 17 - Initial Simulation

The first version of our project was simple so that it wouldnt cause confusion in understanding the code. We wanted to create a grid where ants could move around randomly and bounce off the walls and each other. We used Python and Pygame to create the simulation and an `Ant` class to control each ant's movement. The main purpose was to get a working simulation that we could develop later.

## November 19 - Adding Ant Colonies

The next change was adding holes for ants to emerge from. Originally the ants would spawn throught the map when the program began. We  changed this so ants would spawn from three holes at intervals. We also decreased their movement speed and made their movement a little more random.

This made the simulation look natural and allowed the ant population to increase gradually instead of randomly appearing all at once.

## November 27 - Food and Pheromone Trails

We added food sources that ants could discover while exploring. Once an ant found food, it would pick up one unit and return to its original colony. We also added pheromone trails, ants returning with food would leave behind pheromones that other ants could smell and follow.

The purpose of this change was to introduce emergent behavior. Rather than programming every ant to know exactly where the food was, they would follow the trails left behind and find the food using them.

## November 27 - Improving Movement and Food Collection

Some ants would walk past food without collecting it. We also noticed that when multiple ants approached the same food source, they would sometimes collide and prevent each other from collecting food.

To fix this we increased the detection of food for the ants and changed them from bouncing off each other to moving around nearby ants

We also randomized the positions of the food and colony entrances while keeping a minimum distance between them.These changes made the food  collection system more effective and prevented some of the problems with ants getting stuck around food.

## November 27 - Invisible Pheromone Trails

Originally, the pheromone trails were visible on the map. We decided to remove the visual representation of the trails while keeping their functionality the same. This way the user would be able to see the emergent behavior on their own rather than having it layed out in front of them.

## December 1 - HUD and Data Collection

The HUD allowed us to change the number of ants, adjust their movement speed, enable or disable pheromones, pause the simulation, and reset the map.

We also added automatic data collection using a CSV file. The program would record information such as the number of ants, food delivered, remaining food, and elapsed time.

## December 1 - Final Simulation Improvements

We made several final adjustments to improve the simulation. First, we increased the map size to 1200 by 800 pixels and decreased the size of the ants, food and colony entrances. We also increased the spacing between locations to give the ants more room to explore. This would make the program overall more fluid to run rather then the clunky unpolished look it had before.

Next we improved the pheromone system. Trails would gradually weaken over time unless ants continued reinforcing them. We also made ants ignore trails leading to food sources that had already been depleted. This was to fix ants that were outliers from causing issues to the other ants. Instead it would only prove an issue for a moment and then be resolved later so that the ants were able to perform effectively. Finally, we added a condition where the ants return to their colonies once all the food has been collected. After every ant returns home, the simulation displays a message.

## December 1 - Testing and Analysis

Our final research question was:
**Does pheromone communication improve the efficiency of food collection in a ant colony?**

We tested three randomly generated maps, comparing the simulation with pheromones enabled and disabled on each map. For each comparison, the map stayed the same so that both conditions used the same food and colony locations. We then created a separate Python file, `make_plots.py`, to analyze the CSV data and generate graphs comparing completion times and food collection over time.

## Final Project

The final simulation includes random colony and food locations, ant movement and collision avoidance, food collection, invisible pheromone communication, pheromone evaporation, a HUD, and automatic data recording. Our project mainly focuses on the Simulate and Analyze. We used simulation to model ant behavior and data analysis to investigate how pheromone communication affected the colony's performance. The development process involved multiple changes as we found issues with the original code and improved the simulation.