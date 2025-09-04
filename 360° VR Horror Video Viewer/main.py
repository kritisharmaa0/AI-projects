import pygame
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import cv2
import sys
import time


def init_opengl(texture_id):
    glEnable(GL_TEXTURE_2D)
    glEnable(GL_DEPTH_TEST)
    glClearColor(0.0, 0.0, 0.0, 1.0)

    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)


def load_video_frame(cap, texture_id):
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        return

    frame = cv2.resize(frame, (2048, 1024))
    frame = cv2.flip(frame, 0)
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame = np.ascontiguousarray(frame, dtype=np.uint8)

    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, frame.shape[1], frame.shape[0],
                 0, GL_RGB, GL_UNSIGNED_BYTE, frame)


def draw_sphere(quad, yaw, pitch, texture_id):
    glViewport(0, 0, 1024, 512)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(90, 2.0, 0.1, 100.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glTranslatef(0, 0, -2.0)
    glRotatef(pitch, 1, 0, 0)
    glRotatef(yaw, 0, 1, 0)

    glBindTexture(GL_TEXTURE_2D, texture_id)
    gluSphere(quad, 2.0, 64, 64)


def main():
    pygame.init()
    width, height = 1024, 512
    screen = pygame.display.set_mode((width, height), pygame.DOUBLEBUF | pygame.OPENGL)
    pygame.display.set_caption("360° VR Horror Viewer")

    cap = cv2.VideoCapture("horror.mp4")
    if not cap.isOpened():
        print("Error: Could not open video file.")
        pygame.quit()
        sys.exit(1)

    texture = glGenTextures(1)
    init_opengl(texture)

    glBindTexture(GL_TEXTURE_2D, texture)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, 2048, 1024, 0, GL_RGB, GL_UNSIGNED_BYTE, None)

    quad = gluNewQuadric()
    gluQuadricTexture(quad, GL_TRUE)
    gluQuadricOrientation(quad, GLU_INSIDE)

    yaw, pitch = 0.0, 0.0
    clock = pygame.time.Clock()
    paused = False

    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)

    start_time = time.time()
    total_runtime = 120  

    try:
        running = True
        while running:
            if time.time() - start_time > total_runtime:
                running = False

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused

            dx, dy = pygame.mouse.get_rel()
            if not paused:
                yaw += dx * 0.1
                pitch -= dy * 0.1
                pitch = max(-89.0, min(89.0, pitch))

            if not paused:
                load_video_frame(cap, texture)

            draw_sphere(quad, yaw, pitch, texture)
            pygame.display.flip()

            fps = clock.get_fps()
            if fps > 0:
                pygame.display.set_caption(f"360° VR Horror Viewer - {fps:.2f} FPS")
            clock.tick(30)

    except Exception as e:
        print(f"Error: {e}")

    finally:
        cap.release()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    main()
