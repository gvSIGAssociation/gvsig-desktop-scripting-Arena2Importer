# encoding: utf-8

import gvsig

class RuleFixer(object):
  def __init__(self, id, description, canBeUsedInBatchMode=False):
    self.__id = id
    self.__description = description
    self.__canBeUsedInBatchMode = canBeUsedInBatchMode
    
  def getId(self):
    return self.__id

  def getDescription(self):
    return self.__description

  def canBeUsedInBatchMode(self):
    return self.__canBeUsedInBatchMode
    
  def canFix(self, modifiedIssue, originalIssue):
    return True
    
  def getCanFixMessage(self, modifiedIssue, originalIssue):
    return u"Los valores suministrados no arreglan la incidencia"
    
  def getEditableAttributes(self, issue):
    """
    Nombres de los campos de la incidencia que usa este corrector, y que
    por tanto se pueden editar en "Modificar incidencias".
    None = sin restriccion (se pueden editar todos los campos editables).
    """
    return None

  def fix(self, feature, issue):
    pass
    

def main(*args):
    pass
