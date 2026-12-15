# encoding: utf-8

import gvsig

import os, sys
from gvsig import logger
from gvsig import LOGGER_WARN,LOGGER_INFO,LOGGER_ERROR
from gvsig import getResource
from gvsig.commonsdialog import filechooser, confirmDialog, YES_NO_CANCEL, YES, CANCEL, QUESTION

from gvsig.libs.formpanel import FormPanel, FormComponent
from gvsig.commonsdialog import msgbox

from java.awt import Component, Dimension
from java.awt import BorderLayout
from java.awt.event import HierarchyListener, HierarchyEvent
from org.gvsig.tools.dispose import DisposeUtils
from java.lang import Thread
from javax.swing import JButton
from javax.swing import SwingUtilities
from javax.swing import DefaultComboBoxModel, DefaultListModel

from org.gvsig.tools import ToolsLocator
from org.gvsig.tools.observer import Observer
from org.gvsig.tools.swing.api import ToolsSwingLocator, ToolsSwingUtils
from org.gvsig.tools.util import LabeledValueImpl

from org.gvsig.fmap.dal import DALLocator
from org.gvsig.fmap.dal.swing import DALSwingLocator 
from org.gvsig.fmap.dal.swing.AbstractDALActionFactory import AbstractDALActionContext
from org.gvsig.expressionevaluator import ExpressionUtils
from org.gvsig.fmap.dal.store.jdbc import JDBCServerExplorerParameters

#from addons.Arena2Importer.tablas.ARENA2_ACCIDENTES import configurar_featuretype_ARENA2_ACCIDENTES
from addons.Arena2Reader.arena2readerutils import createArena2XMLFileFilter, isArena2File

from javax.swing import JFileChooser

from org.gvsig.tools.dynform import DynFormLocator
from org.gvsig.tools.util import ToolsUtilLocator
from org.gvsig.tools.swing.api import ToolsSwingLocator
from addons.Arena2Importer.integrity.rule import RULE_MODE_IMPORTER

def createFileChooserDialog(title, type, selectionMode, multiselection, initialPath, filter, fileHidingEnabled):
    fcdManager = ToolsUtilLocator.getFileDialogChooserManager()
    dialog = fcdManager.create("arena2_importxml")
    dialog.setDialogTitle(title)
    dialog.setDialogType(type)
    dialog.setFileSelectionMode(selectionMode)
    dialog.setMultiSelectionEnabled(multiselection)
    dialog.setCurrentDirectory(fcdManager.getLastPath("arena2_importxml",initialPath))
    dialog.setFileFilter(filter)
    dialog.setFileHidingEnabled(fileHidingEnabled)
    return dialog

class ShowFormFromIssueActionContext(AbstractDALActionContext):
  def __init__(self, panel):
    AbstractDALActionContext.__init__(self,"Arena2ImportPanelShowFormFromIssue")
    self.panel = panel

  def getSelectedModelRow(self):
    # Fila (en el modelo) de la primera incidencia seleccionada.
    # getStore y getFilterForSelecteds usan siempre la misma.
    table = self.panel.tblIssues
    n = table.getSelectedRow()
    if n<0:
      return -1
    return table.convertRowIndexToModel(n)

  def getStore(self):
    # Store del XML del que procede el accidente de la incidencia.
    n = self.getSelectedModelRow()
    if n<0:
      return None
    pathname = self.panel.report.getSourceFile(n)
    return self.panel.getAccidentStore(pathname)
    
  def getSelectedsCount(self):
    table = self.panel.tblIssues
    return table.getSelectedRowCount()

  def getFilterForSelecteds(self):
    table = self.panel.tblIssues
    n = self.getSelectedModelRow()
    if n<0:
      return None
    ID_ACCIDENTE = table.getModel().getAccidenteId(n)
    exp = ExpressionUtils.createExpression("ID_ACCIDENTE = '%s'" % ID_ACCIDENTE)
    return exp

class FilesPickerController(FormComponent):
  def __init__(self, lstFileNames, btnAddFile, btnAddFolder, btnRemoveFile):
    self.__changeListener = None
    self.lstFileNames = lstFileNames
    self.btnAddFile = btnAddFile
    self.btnAddFolder = btnAddFolder
    self.btnRemoveFile = btnRemoveFile
    self.lstFileNames.setModel(DefaultListModel())
    self.autobind()
    
  def addChangeListener(self, listener):
    self.__changeListener = listener

  def setEnabled(self, enabled):
    self.lstFileNames.setEnabled(enabled)
    self.btnAddFile.setEnabled(enabled)
    self.btnAddFolder.setEnabled(enabled)
    self.btnRemoveFile.setEnabled(enabled)

  def coerceAndSet(self, fname):
    if fname==None:
      return
    model = self.lstFileNames.getModel()
    model.addElement(fname)
    self.fireChengeEvent()

  def fireChengeEvent(self):
    if self.__changeListener==None:
      return
    self.__changeListener()
    
  def btnAddFile_click(self, *args):    
    dialog = createFileChooserDialog(
      "Seleccione fichero ARENA2",
      JFileChooser.OPEN_DIALOG,
      JFileChooser.FILES_ONLY,
      True, # Multiseleccion
      None, # root path
      createArena2XMLFileFilter(), # Filter
      False # ocultar archivos ocultos
    )
    dialog.showOpenDialog(None)
    files = dialog.getSelectedFiles()
    if files==None or len(files)<1:
      return
    model = self.lstFileNames.getModel()
    for f in files:
     model.addElement(f.getAbsolutePath())
    self.fireChengeEvent()
    
  def btnAddFolder_click(self, *args):
    dialog = createFileChooserDialog(
      "Seleccione carpeta",
      JFileChooser.OPEN_DIALOG,
      JFileChooser.DIRECTORIES_ONLY,
      False, # Multiseleccion
      None, # root path
      None, # Filter
      False # ocultar archivos ocultos
    )
    dialog.showOpenDialog(None)
    folder = dialog.getSelectedFile()
    if folder==None:
      return
    folder = folder.getAbsolutePath()
    paths = list()
    for root, dirs, files in os.walk(folder, followlinks=True):
       for name in files:
         pathname = os.path.join(root, name)
         if isArena2File(pathname):
           paths.append(pathname)
    paths.sort()
    model = self.lstFileNames.getModel()
    for pathname in paths:
      model.addElement(pathname)
    self.fireChengeEvent()

  def btnRemoveFile_click(self, *args):
    n = self.lstFileNames.getSelectedIndex()
    if n<0:
      return
    self.lstFileNames.getModel().removeElementAt(n)
    self.fireChengeEvent()
    
  def get(self):
    model = self.lstFileNames.getModel()
    if model.getSize()<1:
      return None
    files = list()
    for n in xrange(model.getSize()):
      files.append(model.getElementAt(n))
    return files
    
class ExportFromIssueActionContext(AbstractDALActionContext):
  def __init__(self, panel):
    AbstractDALActionContext.__init__(self,"Arena2ImportPanelExportFromIssue")
    self.panel = panel

  def getStore(self):
    return self.panel.report.getStore()
    
class DisposeAccidentStoresOnHide(HierarchyListener):
  # Cierra los stores de los XML cuando el panel deja de mostrarse
  # (al cerrar la ventana del importador).
  def __init__(self, panel):
    self.panel = panel

  def hierarchyChanged(self, event):
    if (event.getChangeFlags() & HierarchyEvent.SHOWING_CHANGED) == 0:
      return
    if not event.getComponent().isShowing():
      self.panel.disposeAccidentStores()

class ImportPanel(FormPanel):
  def __init__(self, importManager):
    FormPanel.__init__(self,getResource(__file__,"importpanel.xml"))
    self.accidentStores = dict() # ruta del XML -> FeatureStore
    self.importManager = importManager
    self.connectionPicker = None
    self.taskStatusController = None
    self.currentFile = None
    self.process = None
    self.report = self.importManager.createReport()
    self.cltTransforms = None
    self.cltRules = None
    self.initComponents()

  def initComponents(self):
    i18n = ToolsLocator.getI18nManager()
    toolsSwingManager = ToolsSwingLocator.getToolsSwingManager()
    dataManager = DALLocator.getDataManager()
    dataSwingManager = DALSwingLocator.getSwingManager()
    taskManager = ToolsSwingLocator.getTaskStatusSwingManager()
    workspace = dataManager.getDatabaseWorkspace("ARENA2_DB")

    self.cltTransforms = toolsSwingManager.createJListWithCheckbox(self.lstTransforms)
    self.cltRules = toolsSwingManager.createJListWithCheckbox(self.lstRules)
    self.cltPostProcesses = toolsSwingManager.createJListWithCheckbox(self.lstPostProcesses)

    self.arena2filePicker = FilesPickerController(
      self.lstArena2Files,
      self.btnArena2FilesAddFile,
      self.btnArena2FilesAddFolder,
      self.btnArena2FilesRemoveFile
    )
    self.arena2filePicker.addChangeListener(self.doFileChanged)

    self.taskStatusController = taskManager.createTaskStatusController(
      self.lblTaskTitle,
      self.lblTaskMessage,
      self.pgbTaskProgress
    )
    self.btnImportar.setEnabled(False)
    self.btnCheckIntegrity.setEnabled(False)
    self.setVisibleTaskStatus(False)

    dataSwingManager.setStoreAction(self.btnVerAccidente2, "ShowForm", True, ShowFormFromIssueActionContext(self))
    dataSwingManager.setStoreAction(self.btnExportIssues, "Export", True, ExportFromIssueActionContext(self))

    model = DefaultListModel()
    for factory in self.importManager.getTransformFactories():
      model.addElement(factory.getName())
    self.cltTransforms.setModel(model)
    
    model = DefaultListModel()
    for factory in self.importManager.getRuleFactories():
      model.addElement(factory.getName())
    self.cltRules.setModel(model)

    model = DefaultListModel()
    for factory in self.importManager.getPostProcessFactories():
      model.addElement(factory.getName())
    self.cltPostProcesses.setModel(model)

    n = 0
    for factory in self.importManager.getRuleFactories():
      if factory.isSelectedByDefault():
        self.cltRules.toggleCheck(n)
      n+=1

    n = 0
    for factory in self.importManager.getTransformFactories():
      if factory.isSelectedByDefault():
        self.cltTransforms.toggleCheck(n)
      n+=1

    n = 0
    for factory in self.importManager.getPostProcessFactories():
      if factory.isSelectedByDefault():
        self.cltPostProcesses.toggleCheck(n)
      n+=1

    pool = dataManager.getDataServerExplorerPool()
    model = DefaultComboBoxModel()
    select = -1
    n = 0
    for entry in pool:
      if isinstance(entry.getExplorerParameters(), JDBCServerExplorerParameters):
        conn = entry.getExplorerParameters()
        workspace = dataManager.createDatabaseWorkspaceManager(conn)
        if workspace.isValidStoresRepository():
          label = workspace.getLabelOrId()
          if label in (None,""):
            label = conn.getUrl()
          else:
            label = label + " [" + conn.getUrl() + "]"
          if workspace.isConnected():
            label = "<html><b>%s</b></html>"%label
          model.addElement(LabeledValueImpl(label, workspace))
          if "arena" in workspace.getId().lower():
            select = n
          n += 1
    self.cboWorkspace.setModel(model)
    self.cboWorkspace.setSelectedIndex(select)
    self.cboWorkspace.addActionListener(self.doFileChanged)

    self.tblIssues.setModel(self.report.getTableModel())
    
    self.report.setCellEditors(self.tblIssues)
    
    if workspace == None:
      self.arena2filePicker.setEnabled(False)

    self.lblIssuesMessage.setText("")
    self.tblIssues.getSelectionModel().addListSelectionListener(self.issuesSelectionChanged)
    self.tblIssues.setAutoCreateRowSorter(True)
    
    swingManager = ToolsSwingLocator.getToolsSwingManager()
    swingManager.createTableColumnAdjuster(self.tblIssues)
    self.btnVerAccidente2.setEnabled(False)
    self.btnModifyIssues.setEnabled(False)

    ToolsSwingUtils.ensureRowsCols(self.asJComponent(),25,100,30,150)
    self.asJComponent().addHierarchyListener(DisposeAccidentStoresOnHide(self))

  def getAccidentStore(self, pathname):
    # Devuelve el store del XML indicado, abriendolo solo la primera vez.
    if pathname in (None, ""):
      return None
    store = self.accidentStores.get(pathname, None)
    if store != None:
      return store
    try:
      dataManager = DALLocator.getDataManager()
      store = dataManager.openStore("ARENA2", "file", pathname, "CRS", "EPSG:25830")
    except:
      ex = sys.exc_info()[1]
      logger("Error abriendo el fichero ARENA2 %r. %s" % (pathname, str(ex)), LOGGER_WARN, ex)
      self.message(u"No se ha podido abrir el fichero %s" % pathname)
      return None
    self.accidentStores[pathname] = store
    return store

  def disposeAccidentStores(self):
    stores = self.accidentStores
    self.accidentStores = dict()
    for store in stores.values():
      DisposeUtils.disposeQuietly(store)

  def hasAccidentSource(self, row):
    # La incidencia tiene fichero origen y el fichero sigue existiendo.
    pathname = self.report.getSourceFile(row)
    if pathname in (None, ""):
      return False
    return os.path.isfile(pathname)

  def btnImportAll_click(self, *args):
    self.doSelectImport(True)
    
  def btnImportNone_click(self, *args):
    self.doSelectImport(False)

  def doSelectImport(self, select):
    if self.tblIssues.isEditing():
      editor = self.tblIssues.getCellEditor()
      if not editor.stopCellEditing():
        editor.cancelCellEditing()
    report = self.report
    selectionModel = self.tblIssues.getSelectionModel()
    if selectionModel.isSelectionEmpty():
      report.setSelectedAll(select)
      #for row in range(len(report)):
      #  report.setSelected(row, select)
    else:
      for row in xrange(selectionModel.getMinSelectionIndex(), selectionModel.getMaxSelectionIndex()+1):
        if selectionModel.isSelectedIndex(row):
          row = self.tblIssues.convertRowIndexToModel(row)
          report.setSelected(row, select)
  
  def btnModifyIssues_click(self, *args):
    if self.tblIssues.isEditing():
      editor = self.tblIssues.getCellEditor()
      if not editor.stopCellEditing():
        editor.cancelCellEditing()
    selectionModel = self.tblIssues.getSelectionModel()
    if selectionModel.isSelectionEmpty():
      return
    report = self.report
    store = report.getStore()
    ft = store.getDefaultFeatureType()
    """
    ft = store.getDefaultFeatureType().getCopy()
    for attr in ft:
      isHidden = not attr.getTags().getBoolean("editable",False)
      attr.setHidden(isHidden)
   """
    # Filas (del modelo) seleccionadas. Las mismas para el formulario,
    # la comprobacion y el guardado.
    rows = list()
    for row in xrange(selectionModel.getMinSelectionIndex(), selectionModel.getMaxSelectionIndex()+1):
      if selectionModel.isSelectedIndex(row):
        rows.append(self.tblIssues.convertRowIndexToModel(row))
    if len(rows)==1:
      f = store.createNewFeature(ft,report.getIssue(rows[0]))
    else:
      f = store.createNewFeature(ft,False)

    # Campos que gestionan los correctores de las incidencias seleccionadas
    # (None = sin restriccion).
    fixerNames = self.getEditableAttributes(rows)
    editableNames = set()

    dynformManager = DynFormLocator.getDynFormManager()
    x = f.getAsDynObject()
    formDef = dynformManager.getDefinition(ft)
    for definition in formDef:
      attr = ft.get(definition.getName())
      editable = attr.getTags().getBoolean("editable",False)
      if fixerNames != None:
        editable = editable and attr.getName() in fixerNames
      if editable:
        editableNames.add(attr.getName())
      definition.setReadOnly(not editable)
      definition.getTags().set("dynform.readonly", not editable)
      if attr.getDataProfileName() != None:
        definition.setSubtype(attr.getDataProfileName())
    form = dynformManager.createJDynForm(formDef)
    form.setValues(x)
    winManager = ToolsSwingLocator.getWindowManager()
    form.asJComponent().setPreferredSize(Dimension(500,400))
    dialog = winManager.createDialog(form.asJComponent(), "Modificar incidencias", None, winManager.BUTTONS_OK_CANCEL)
    dialog.show(winManager.MODE.DIALOG)
    if dialog.getAction() == winManager.BUTTON_OK:
      form.getValues(x)

      # 1. Comprobar que los valores arreglan todas las incidencias seleccionadas
      for row in rows:
        issue = report.getIssue(row)
        if not self.canFix(f, issue):
          msg = self.getCanFixMessage(f, issue)
          if msg != None:
            msgbox(msg)
          return

      # 2. Guardar solo los campos habilitados en el formulario
      for row in rows:
        issue = report.getIssue(row).getEditable()
        for name in editableNames:
          issue.set(name, f.get(name))
        report.putIssue(row,issue)
      report.refresh()

  def getEditableAttributes(self, rows):
    """
    Devuelve el conjunto de nombres de campos de la incidencia que se
    pueden editar para las filas indicadas, o None si no hay restriccion.

    - Una incidencia sin corrector no deja editar ningun campo.
    - Un corrector que devuelve None no restringe (comportamiento anterior).
    - Con varias filas, solo los campos comunes a todas.
    - SELECTED ("Importar") es siempre editable.
    """
    result = None
    restricted = False
    for row in rows:
      issue = self.report.getIssue(row)
      if issue == None:
        continue
      fixer = None
      fixerID = issue.get("FIXERID")
      if fixerID != None:
        fixer = self.importManager.getFixer(fixerID)
      if fixer == None:
        names = set()
      else:
        names = fixer.getEditableAttributes(issue)
        if names == None:
          continue
        names = set(names)
      if not restricted:
        result = names
        restricted = True
      else:
        result = result & names
    if not restricted:
      return None
    result.add("SELECTED")
    return result

  def canFix(self, feature, issue):
    fixerID=issue.get("FIXERID")
    if fixerID==None:
      return True
    fixer = self.importManager.getFixer(fixerID)
    if fixer==None:
      return True
    return fixer.canFix(feature, issue)

  def getCanFixMessage(self, feature, issue):
    fixerID=issue.get("FIXERID")
    if fixerID==None:
      return ""
    fixer = self.importManager.getFixer(fixerID)
    if fixer==None:
      return ""
    return fixer.getCanFixMessage(feature, issue)

      
  def setVisibleTaskStatus(self, visible):
    self.lblTaskTitle.setVisible(visible)
    self.pgbTaskProgress.setVisible(visible)
    self.lblTaskMessage.setVisible(visible)

  def message(self, s):
    if not isinstance(s, basestring):
      s=str(s)
    self.lblIssuesMessage.setText(s)
    
  def issuesSelectionChanged(self, event):
    row = self.tblIssues.getSelectedRow()
    if row<0 :
      self.btnVerAccidente2.setEnabled(False)
      self.btnModifyIssues.setEnabled(False)
      return 
    row = self.tblIssues.convertRowIndexToModel(row)
    self.btnVerAccidente2.setEnabled(self.hasAccidentSource(row))
    self.btnModifyIssues.setEnabled(True)
    model = self.tblIssues.getModel()
    x = model.getValueAt(row,3) #model.getColumnCount()-1)
    self.message(x)
    
  def doFileChanged(self, *args):
    arena2files = self.arena2filePicker.get()
    arena2workspace = self.cboWorkspace.getSelectedItem()
    if arena2files==None or arena2workspace==None:
      self.btnCheckIntegrity.setEnabled(False)
      self.btnImportar.setEnabled(False)
      return
    if self.currentFile==arena2files[0] :
      return
    self.btnCheckIntegrity.setEnabled(True)
    self.btnImportar.setEnabled(True)
    self.btnClose.setEnabled(True)

  def updateComponents(self, process=None):
    if not SwingUtilities.isEventDispatchThread():
      SwingUtilities.invokeLater(lambda :self.updateComponents())
      return
    try:
      if self.process == None:
        self.btnClose.setEnabled(True)
        self.btnCheckIntegrity.setEnabled(True)
        self.btnImportar.setEnabled(True)
        if self.report != None:
         self.report.setEnableUpdateUI(True)
        return

      status = self.process.getStatus()
      self.btnClose.setEnabled(not status.isRunning())
      self.btnCheckIntegrity.setEnabled(not status.isRunning())
      self.btnImportar.setEnabled(not status.isRunning())
      if self.report != None:
        self.report.setEnableUpdateUI(not status.isRunning())

      self.setVisibleTaskStatus(status.isAborted())
    except:
      print "Ups!, se ha producido un error"


  def btnRemoveIssues_click(self, *args):
    self.disposeAccidentStores()
    self.report.removeAll()
    self.tblIssues.setModel(self.report.getTableModel())
    self.message("")
   

  def btnCheckIntegrity_click(self, *args):
    files = self.arena2filePicker.get()
    if files == None:
      return
    # Los XML pueden haber cambiado desde la ultima comprobacion
    self.disposeAccidentStores()
    
    ws = self.cboWorkspace.getSelectedItem().getValue()
    if not ws.isConnected():
      res = confirmDialog(u"No está conectado al espacio de trabajo '%s' \n¿Desea conectarse antes de continuar?"%ws.getLabelOrId(),"ARENA2 Importar accidentes", YES_NO_CANCEL, QUESTION)
      if res==CANCEL:
        return
      if res == YES:
        ws.connect()

    self.btnClose.setEnabled(False)
    self.btnImportar.setEnabled(False)
    self.btnCheckIntegrity.setEnabled(False)

    rules = list()
    status = self.importManager.createStatus("ARENA2 validando", self)
    self.taskStatusController.bind(status)
    self.setVisibleTaskStatus(True)

    n = 0
    for ruleFactory in self.importManager.getRuleFactories():
      if self.cltRules.getCheckedModel().isSelectedIndex(n):
        rule = ruleFactory.create(workspace=ws)
        rule.setMode(RULE_MODE_IMPORTER)
        rules.append(rule)
      n+=1
    if len(rules)==0 :
      self.btnClose.setEnabled(True)
      self.btnImportar.setEnabled(True)
      self.btnCheckIntegrity.setEnabled(True)
      self.setVisibleTaskStatus(False)
      return 

    self.report.setEnableUpdateUI(False)
    self.process = self.importManager.createValidatorProcess(
      files,
      self.report,
      status=status,
      rules = rules,
      workspace=ws
    )
    self.process.add(self.showValidatorFinishMessage)
    self.process.add(self.updateComponents)    
    th = Thread(self.process, "ARENA2_validator")
    th.start()

  def showValidatorFinishMessage(self, process):
    if not SwingUtilities.isEventDispatchThread():
      SwingUtilities.invokeLater(lambda :self.showValidatorFinishMessage(process))
      return

    if not process.getStatus().isAborted():
      self.message("Total %s incidencias en %s accidentes" % (
          len(process.getReport()),
          len(process)
        )
      )

  def showImportFinishMessage(self, process):
    if not SwingUtilities.isEventDispatchThread():
      SwingUtilities.invokeLater(lambda :self.showImportFinishMessage(process))
      return

    if not process.getStatus().isAborted():
      self.message(u"Importación terminada")
  
  def btnImportar_click(self, *args):
    files = self.arena2filePicker.get()
    if files == None:
      return
      
    transforms = list()
    ws = self.cboWorkspace.getSelectedItem().getValue()
    if not ws.isConnected():
      res = confirmDialog(u"No está conectado al espacio de trabajo '%s' \n¿Desea conectarse antes de continuar?"%ws.getLabelOrId(),"ARENA2 Importar accidentes", YES_NO_CANCEL, QUESTION)
      if res ==CANCEL:
        return
      if res == YES:
        ws.connect()

    status = self.importManager.createStatus("ARENA2 Importador", self)
    self.taskStatusController.bind(status)
    self.setVisibleTaskStatus(True)
    self.btnClose.setEnabled(False)

    n = 0
    for transform in self.importManager.getTransformFactories():
      if self.cltTransforms.getCheckedModel().isSelectedIndex(n):
        transforms.append(transform.create(workspace=ws))
      n+=1

    names = list()
    checkModel = self.cltPostProcesses.getCheckedModel()
    for n in range(checkModel.getMinSelectionIndex(), checkModel.getMaxSelectionIndex()+1):
      if checkModel.isSelectedIndex(n):
        names.append(self.cltPostProcesses.getModel().getElementAt(n))
    postprocess = None
    if len(names) > 0:
      postprocess = self.importManager.createPostProcessProcess(
        ws,
        names,
        expressionFilter=None,
        status=status
      )

    self.process = self.importManager.createImportProcess(
      files,
      ws,
      self.report,
      status,
      transforms = transforms,
      postprocess = postprocess
      #, deleteChildrensAlways = ??
    )

    self.process.add(self.showImportFinishMessage)
    self.process.add(self.updateComponents)

    th = Thread(self.process, "ARENA2_import")
    th.start()

def main(*args):
    from addons.Arena2Importer.Arena2ImportLocator import getArena2ImportManager
    
    manager = getArena2ImportManager()
    messages = manager.checkRequirements()
    if messages!=None:
      msgbox("\n".join(messages))
      return
    dialog = manager.createImportDialog()
    dialog.showWindow("ARENA2 Importar accidentes")

def main0(*args):
  pass  
    