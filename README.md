# Jingle Tree

A Christmas tree that moves.

Jingle Tree is built in layers. Each layer bends and sways on its own joint,
driven by serial bus servos, and glows from the inside. The tree sings carols
and tells stories through movement alone. It has no face.

Work in progress. Build files, code and photos will be added here as the tree
takes shape.

## Planned parts

- Six Feetech ST3215 serial bus servos (7.4 V)
- A serial bus servo driver board
- Lights inside each layer
- A 3D-printed bending frame

## What is here

- [`models/`](models): the printed parts
- [`show/`](show): the program that moves and lights the tree, scene by scene
- [`firmware/led-bridge/`](firmware/led-bridge): one USB cable for servos and LEDs
