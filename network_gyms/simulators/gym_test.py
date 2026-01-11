import gym
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__),'..'))
import network_gyms

from network_gyms.envs import TEControllerEnv
#from lib import model, common
import random
import argparse
import logging
logger = logging.getLogger(__name__)


# Graph the reward as function of iterations
# Graph the reward output from ddpg


def gym_basictest():
    env = gym.make("network_gyms:TEController-v0")

    obs = env.reset()
    #print(env.observation_space)
    total_reward = 0
    total_steps = 0


    while True:
        action = env.action_space.sample()
        print("Action: ", action)
        #print(action)
        obs, reward, done, _ = env.step(action)
        total_reward = reward
        total_steps += 1

        if done:
            break

        print("Episode steps %d Total reward is %.4f" % (total_steps, total_reward))

        # Log the test results to Weights & Biases


gym_basictest()