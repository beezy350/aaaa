3D action-figure fight renderer (three.js in headless Chromium, swiftshader).
models/ (not committed): Brute.glb from hinlocaesar/boxing-game assets/raw, CMU mocap BVH 14_03 and 13_17 from una-dinosauria/cmu-mocap.
python3 mkshots.py -> shots.json ; Q="shot=N" node render.js prod.html fr3d/N 30 720 1280 ;
then python3 ../breakdown3d.py spec3d.json voice_dir fr3d out.mp4
