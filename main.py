# Calculator class
class Calculator:
 def __init__(self):
   self.memory = 0

 def add(self, num):
   self.memory += num

 def subtract(self, num):
   self.memory -= num

 def multiply(self, num):
   self.memory *= num

 def divide(self, num):
   self.memory /= num

 def get_memory(self):
   return self.memory

 