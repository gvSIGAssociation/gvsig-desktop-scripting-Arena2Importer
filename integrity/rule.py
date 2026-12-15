# encoding: utf-8

import gvsig

RULE_MODE_IMPORTER = 0
RULE_MODE_VALIDATOR = 1

class Rule(object):
  def __init__(self, factory):
    self.__factory = factory
    self.__actions = list()
    self.__mode = RULE_MODE_IMPORTER

  def execute(self, report, feature):
    pass
    
  def getName(self):
    return self.__factory.getName()
    
  def getFactory(self):
    return self.__factory
    
  def getActions(self):
    return self.__actions
    
  def getAction(self, name):
    for action in self.__actions:
      if action.getName() == name:
        return action
    return None

  def restart(self):
    pass

  def setMode(self, mode):
    self.__mode = mode

  def getMode(self):
    return self.__mode

class RuleFactory(object):
  def __init__(self, id):
    self.__id = id
    
  def getName(self):
    return self.__id

  def create(self, **args):
    rule = Rule(self, **args)
    return rule

  def checkRequirements(self):
    return None
    
  def isSelectedByDefault(self):
    return True

  def selfConfigure(self): 
    # Crea los requisitos como tablas o nuevas columnas
    return
        
def main(*args):

    #Remove this lines and add here your code

    print "hola mundo"
    pass
