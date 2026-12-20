# Hiwonder MentorPi Ackermann chassis meshes

CAD meshes of the Hiwonder MentorPi Ackermann chassis, used by `urdf/mentorpi_real.urdf` (the
detailed model of the physical robot in Gazebo). They come from the MentorPi ROS 2 package
supplied with the robot (`mentorpi_description/meshes/acker/`) and remain Hiwonder's files.

```
base_link.STL  cam_Link.STL  imu_link.stl  lidar_Link.STL
wheel_lb_Link.STL  wheel_lf_Link.STL  wheel_rb_Link.STL  wheel_rf_Link.STL
```

The chassis collides through `base_link.STL`; the wheels collide as cylinders. The simplified
model `urdf/hospitalnav_robot.urdf` needs none of these files.
