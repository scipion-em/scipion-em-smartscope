# **************************************************************************
# *
# * Authors:  Alberto Garcia Mena   (alberto.garcia@cnb.csic.es)
# *
# *
# * Unidad de  Bioinformatica of Centro Nacional de Biotecnologia , CSIC
# *
# * This program is free software; you can redistribute it and/or modify
# * it under the terms of the GNU General Public License as published by
# * the Free Software Foundation; either version 3 of the License, or
# * (at your option) any later version.
# *
# * This program is distributed in the hope that it will be useful,
# * but WITHOUT ANY WARRANTY; without even the implied warranty of
# * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# * GNU General Public License for more details.
# *
# * You should have received a copy of the GNU General Public License
# * along with this program; if not, write to the Free Software
# * Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA
# * 02111-1307  USA
# *
# *  All comments concerning this program package may be sent to the
# *  e-mail address 'scipion@cnb.csic.es'
# *
# **************************************************************************

from pwem.viewers import ObjectView
from pwem.viewers.showj import *
from pyworkflow.viewer import DESKTOP_TKINTER, WEB_DJANGO, ProtocolViewer
from smartscope.protocols.protocol_feedback_filter import smartscopeFeedbackFilter
from smartscope.protocols.protocol_feedback_2D import smartscopeFeedback2D
from smartscope.protocols.protocol_feedback import smartscopeFeedback
from smartscope.protocols.protocol_smartscope import smartscopeConnection
from pyworkflow.protocol.params import LabelParam
from pwem.objects import SetOfClasses2D

# === Standard Library Imports ===
import base64
import io
import math
import os
import re
import threading
import webbrowser
from pathlib import Path

# === Third-Party Library Imports ===
import dash
from dash import Dash, dcc, html, Output, Input, ALL, callback_context
from dash.dependencies import Input, Output, State
import matplotlib.pyplot as plt
import mrcfile
import json
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from PIL import Image as PILImage, ImageDraw
import io
import mrcfile
import socket

# === Local Application Imports ===
from smartscope import Plugin
from ..constants import SMARTSCOPE_TOKEN, SMARTSCOPE_LOCALHOST, SMARTSCOPE_DATA_SESSION_PATH, TO_PLOT_JSON, ATTEMPTS_FREE_PORT
from ..pyclient.basic import MainPyClient
#from ..objects.dataCollection import *


# class DataViewer_smartscope(ProtocolViewer):
#     _targets = [smartscopeConnection]
#     _label = 'viewer feedback holes filter'
#     _environments = [DESKTOP_TKINTER, WEB_DJANGO]
#
#     def _defineParams(self, form):
#         form.addSection(label='Visualization')
#         group = form.addGroup('Outputs to view')
#         group.addParam('visualizeGrids', LabelParam,
#                        label="Visualize grids",
#                        help="")
#         group.addParam('visualizeAtlas', LabelParam,
#                        label="Visualize atlas",
#                        help="")
#         group.addParam('visualizeSquares', LabelParam,
#                        label="Visualize squares",
#                        help="")
#         group.addParam('visualizeHoles', LabelParam,
#                        label="Visualize holes",
#                        help="")
#         group.addParam('visualizeMovies', LabelParam,
#                        label="Visualize movies",
#                        help="")
#         group2 = form.addGroup('Smartscope app')
#         group2.addParam('browserApp', LabelParam,
#                        label="Open the Smartscope app session",
#                        help="")
#
#     def _getVisualizeDict(self):
#         return {
#                  'visualizeGrids': self._visualizeGrids,
#                  'visualizeAtlas': self._visualizeAtlas,
#                  'visualizeSquares': self._visualizeSquares,
#                  'visualizeHoles': self._visualizeHoles,
#                  'visualizeMovies': self._visualizeMovies,
#                  'browserApp': self._browserApp,
#         }
#
#     def _visualizeGrids(self, e=None):
#         views = []
#         labels = ('_grid_id _status _position _hole_angle _mesh_angle _quality _status _start_time _last_update _mesh_size mesh_material _hole_type')
#         if hasattr(self.protocol, 'Grids'):
#             views.append(ObjectView(self._project,
#                                            self.protocol.Grids.strId(),
#                                            self.protocol.Grids.getFileName(),
#                                viewParams={VISIBLE: labels,
#                                            SORT_BY: labels}))
#             return views
#
#
#     def _visualizeAtlas(self, e=None):
#         views = []
#         labels = ('_pngDir _atlas_id _binning_factor _status _completion_time _shape_x _shape_y _sampligRate')
#         if hasattr(self.protocol, 'Atlas'):
#             views.append(ObjectView(self._project,
#                                            self.protocol.Atlas.strId(),
#                                            self.protocol.Atlas.getFileName(),
#                                viewParams={ORDER: labels,
#                                            VISIBLE: labels,
#                                            RENDER: '_pngDir',
#                                            MODE: MODE_MD}))
#             return views
#
#
#     def _visualizeSquares(self, e=None):
#         views = []
#         labels = ('_pngDir _square_id _status _selected _completion_time _area _shape_x _shape_y _sampligRate')
#         if hasattr(self.protocol, 'Squares'):
#             views.append(ObjectView(self._project,
#                                           self.protocol.Squares.strId(),
#                                           self.protocol.Squares.getFileName(),
#                                           viewParams={ORDER: labels,
#                                                       VISIBLE: labels,
#                                                       RENDER: '_pngDir',
#                                                       MODE: MODE_MD}))
#             return views
#
#
#     def _visualizeHoles(self, e=None):
#         from pwem.viewers.mdviewer.viewer import MDView
#         views = []
#         labels = (' _rawDir _selector_value _selected _completion_time _shape_x _shape_y _sampligRate _area')
#         if hasattr(self.protocol, 'Holes'):
#             #views.append(MDView(self.protocol.Holes, self.protocol, self._project.port))
#             views.append(ObjectView(self._project,
#                                           self.protocol.Holes.strId(),
#                                           self.protocol.Holes.getFileName(),
#                                           viewParams={ORDER: labels,
#                                                       VISIBLE: labels,
#                                                       RENDER: '_rawDir',
#                                                       MODE: MODE_MD}))
#             return views
#
#     def _visualizeMovies(self, e=None):
#         views = []
#         labels = ('_micName _hm_id _hole_id _status _completion_time _samplingRate _shape_x _shape_y')
#         if hasattr(self.protocol, 'MoviesSS'):#
#             views.append(ObjectView(self._project,
#                                     self.protocol.MoviesSS.strId(),
#                                     self.protocol.MoviesSS.getFileName(),
#                                     viewParams={VISIBLE: labels,
#                                                 MODE: MODE_MD,
#                                                 SORT_BY: labels}))
#             return views
#
#     def _browserApp(self, e=None):
#         with open(os.path.join(self.protocol._getExtraPath(), 'URLsmartscopeSession.txt'), 'r') as fi:
#             urlsmartscope = fi.read()
#         webbrowser.open(urlsmartscope)
#
#
# class SmartscopeFilterFeedbackViewer(ProtocolViewer):
#     """
#
#     """
#     _label = 'viewer feedback holes filter'
#     _environments = [DESKTOP_TKINTER, WEB_DJANGO]
#     _targets = [smartscopeFeedbackFilter]
#
#     def _defineParams(self, form):
#         form.addSection(label='Visualization')
#         group = form.addGroup('Holes')
#         group.addParam('visualizePassFilteredHoles', LabelParam,
#                        label="Visualize pass filter holes",
#                        help="")
#         group.addParam('visualizeRejectedHoles', LabelParam,
#                        label="Visualize rejected holes by filters",
#                        help="")
#         group2 = form.addGroup('Statistics')
#         group2.addParam('visualizeHistograms', LabelParam,
#                        label="Visualize the histograms of intensity",
#                        help="Visualize the histograms of intensity per holes. The last serie"
#                             " is scattered and the first (the older) and the last (newest) 5 gaussian reconstructions")
#
#     def _getVisualizeDict(self):
#         return {
#                  'visualizePassFilteredHoles': self._visualizePassFilteredHoles,
#                  'visualizeRejectedHoles': self._visualizeRejectedHoles,
#                  'visualizeHistograms': self._visualizeHistograms,
#                 }
#
#     def _visualizePassFilteredHoles(self, e=None):
#         views = []
#         if hasattr(self.protocol, 'SetOfHolesPassFilter'):
#             labels = ('_rawDir _selector_value _selected _completion_time _shape_x _shape_y _sampligRate _area')
#             views.append(ObjectView(self._project,
#                                     self.protocol.SetOfHolesPassFilter.strId(),
#                                     self.protocol.SetOfHolesPassFilter.getFileName(),
#                                     viewParams={ORDER: labels,
#                                                 VISIBLE: labels,
#                                                 RENDER: '_rawDir',
#                                                 MODE: MODE_MD}))
#             return views
#
#     def _visualizeRejectedHoles(self, e=None):
#         views = []
#         if hasattr(self.protocol, 'SetOfHolesRejected'):
#             labels = ('_rawDir _selector_value _selected _completion_time _shape_x _shape_y _sampligRate _area')
#             views.append(ObjectView(self._project,
#                                           self.protocol.SetOfHolesRejected.strId(),
#                                           self.protocol.SetOfHolesRejected.getFileName(),
#                                           viewParams={ORDER: labels,
#                                                         VISIBLE: labels,
#                                                         RENDER: '_rawDir',
#                                                         MODE: MODE_MD}))
#             return views
#
#     def _visualizeHistograms(self, e=None):
#         import os
#         with open(os.path.join(self.protocol._getExtraPath(),'gridsName.txt'), 'r') as fi:
#             self.gridsList = [line.strip() for line in fi]
#         for grid in self.gridsList:
#             dictFiles = {}
#             files = os.listdir(self.protocol._getExtraPath())
#
#             for f in files:
#                 if f.find('{}-rangeI'.format(grid)) != -1:
#                     dictFiles['rangeI'] = f
#                 elif f.find('{}-totalHist'.format(grid)) != -1:
#                     dictFiles['totalHist'] = f
#                 elif f.find('{}-withMicsHist'.format(grid)) != -1:
#                     dictFiles['withMicsHist'] = f
#                 elif f.find('{}-passHist'.format(grid)) != -1:
#                     dictFiles['passHist'] = f
#                 elif f.find('{}-rejectedHist'.format(grid)) != -1:
#                     dictFiles['rejectedHist'] = f
#
#
#             listRanges = {'rangeI': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['rangeI'])),
#             'totalHist': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['totalHist'])),
#             'withMicsHist': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['withMicsHist'])),
#             'passHist': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['passHist'])),
#             'rejectedHist': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['rejectedHist']))}
#
#
#             #PLOT 1#####################
#             nBins = len(listRanges['rangeI'])
#             bin_width = (listRanges['rangeI'][-1] - listRanges['rangeI'][0]) / nBins
#             bin_edges = np.linspace(listRanges['rangeI'][0], listRanges['rangeI'][-1], nBins + 1)
#             x_positions = (bin_edges[:-1] + bin_edges[1:]) / 2
#             fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 10), sharex=True)
#             fig.canvas.manager.set_window_title('Histograms holes smartscope')
#             ax1.bar(x_positions, listRanges['totalHist'], color='black', edgecolor='black', width=bin_width * 0.95,linewidth=2, label='Total possible Micrographs (based on holes availability)', alpha=0.2)
#             bars_with_mics = ax1.bar(x_positions, listRanges['withMicsHist'], color='blue', edgecolor='blue', width=bin_width * 0.95,linewidth=2,  label='Micrographs acquired', alpha=0.2)
#             bars_pass = ax1.bar(x_positions, listRanges['passHist'], color='green', edgecolor='green', width=bin_width * 0.95, linewidth=2, label='Micrographs pass filters', alpha=0.2)
#             ax1.set_ylabel('Number of Micrographs')
#             ax1.set_title('Histogram holes behave')
#             ax1.legend(loc='upper right')
#             plt.xticks(np.round(bin_edges).astype(int) , rotation=0, ha='right')  # Rotate labels for better readability
#             ax1.set_xticks(np.round(bin_edges).astype(int) )  # Apply to ax1
#             ax1.set_xticklabels([f'{edge:.2f}' for edge in bin_edges], rotation=45, ha='right')
#
#             for bar in  bars_with_mics:
#                 height = bar.get_height()
#                 if height > 0:
#                     ax1.text(
#                         bar.get_x() + bar.get_width() / 2,
#                         height,
#                         f'{height:.0f}',
#                         ha='left', va='bottom', fontsize=8, color='blue', rotation=45
#                     )
#             for bar in bars_pass:
#                 height = bar.get_height()
#                 if height > 0:
#                     ax1.text(
#                         bar.get_x() + bar.get_width() / 2,
#                         height,
#                         f'{height:.0f}',
#                         ha='right', va='bottom', fontsize=8, color='green', rotation=45
#                     )
#
#
#             #PLOT 2#####################
#             ratioHist = np.divide(listRanges['passHist'], listRanges['withMicsHist'], out=np.zeros_like(listRanges['withMicsHist'], dtype=float),
#                                   where=(listRanges['passHist'] != 0))
#             barHist = ax2.bar(x_positions, ratioHist, color='indigo', edgecolor='indigo', linewidth=2, width=bin_width * 0.95,
#                     label='Micrographs pass filters / Total Micrographs', alpha=0.2)
#             ax2.set_ylabel('Micrographs acquired / Micrographs pass filters')
#             ax2.legend(loc='upper right')
#             ax2.set_ylim(0, 1)
#             ax2.set_xticks(np.round(bin_edges).astype(float))
#             ax2.set_xticklabels([f'{edge:.2f}' for edge in bin_edges], rotation=0, ha='center')
#             plt.xlabel('Intensity range of Holes')
#
#             for bar in barHist:
#                 height = bar.get_height()
#                 if height > 0:
#                     ax2.text(
#                         bar.get_x() + bar.get_width() / 2,
#                         height,
#                         f'{(height * 100):.0f}%',
#                         ha='center', va='bottom', fontsize=8, color='indigo'
#                     )
#
#             plt.tight_layout()
#
#             plt.show()
#
#
# class SmartscopeParticlesFeedbackInteractive(ProtocolViewer):
#     _label = 'viewer feedback holes particles'
#     _environments = [DESKTOP_TKINTER, WEB_DJANGO]
#     _targets = [smartscopeFeedback2D]
#
#     def _defineParams(self, form):
#         form.addSection(label='Visualization')
#         group = form.addGroup('Holes')
#         group.addParam('visualizeBestHolesWithParticles', LabelParam,
#                        label="Visualize best 100 holes by good particles",
#                        help="")
#         group2 = form.addGroup('Statistics')
#         group2.addParam('interactiveClassHoles', LabelParam,
#                        label="Class distribution of particles by intensity",
#                        help="")
#
#
#     def _getVisualizeDict(self):
#         return {
#                  'visualizeBestHolesWithParticles': self._visualizeBestHolesWithParticles,
#                  'interactiveClassHoles': self._interactiveClassHoles,
#                  #'interactiveParticlesInHoles': self._interactiveParticlesInHoles,
#                 }
#
#     def _visualizeBestHolesWithParticles(self, e=None):
#         views = []
#         if hasattr(self.protocol, 'SetOfBestHoles'):
#             labels = ('_pngDir _hole_id _grid_id _goodParticles _badParticles _totalParticles _meanLocalIntensity')
#             views.append(ObjectView(self._project,
#                                     self.protocol.SetOfBestHoles.strId(),
#                                     self.protocol.SetOfBestHoles.getFileName(),
#                                     viewParams={VISIBLE: labels,
#                                                 RENDER: '_rawDir',
#                                                 SORT_BY: labels}))
#             return views
#
#     def _interactiveClassHoles(self, e=None):
#         self.dataCollection()
#         self.dataManipulation()
#         self.plotlySetup()
#
#     def dataCollection(self):
#             with open(os.path.join(self.protocol._getExtraPath(), 'urlSmartscope.txt'), 'r') as fi:
#                 self.urlSmartscope = fi.read()
#             with open(os.path.join(self.protocol._getExtraPath(), 'sessionDetails.txt'), 'r') as fi:
#                 self.sessionDetails = fi.read()
#             with open(os.path.join(self.protocol._getExtraPath(),'gridsName.txt'), 'r') as fi:
#                 self.gridsList = [line.strip() for line in fi]
#             with open(os.path.join(self.protocol._getExtraPath(), 'gridsId.txt'), 'r') as fi:
#                 self.gridsIdList = [line.strip() for line in fi]
#             for grid in self.gridsList:
#                 dictFiles = {}
#                 files = os.listdir(self.protocol._getExtraPath())
#                 for f in files:
#                     if f.find('{}-xBin'.format(grid)) != -1:
#                         dictFiles['xBin'] = f
#                     elif f.find('{}-holeCount'.format(grid)) != -1:
#                         dictFiles['holeCount'] = f
#                     elif f.find('{}-holeTotalCount'.format(grid)) != -1:
#                         dictFiles['holeTotalCount'] = f
#                     elif f.find('{}-bin_edges'.format(grid)) != -1:
#                         dictFiles['bin_edges'] = f
#                     elif f.find('{}-goodBin'.format(grid)) != -1:
#                         dictFiles['goodBin'] = f
#                     elif f.find('{}-good_binTotal'.format(grid)) != -1:
#                         dictFiles['good_binTotal'] = f
#                     elif f.find('{}-badParticles'.format(grid)) != -1:
#                         dictFiles['badParticles'] = f
#                     elif f.find('{}-totalParticles'.format(grid)) != -1:
#                         dictFiles['totalParticles'] = f
#                     elif f.find('{}-stdTotalParticles'.format(grid)) != -1:
#                         dictFiles['stdTotalParticles'] = f
#                     elif f.find('{}-percentGood'.format(grid)) != -1:
#                         dictFiles['percentGood'] = f
#                     elif f.find('{}-particlesPerHole_bin'.format(grid)) != -1:
#                         dictFiles['particlesPerHole_bin'] = f
#                     elif f.find('{}-classes-'.format(grid)) != -1:
#                         classNum = f[f.find('class'):]
#                         match = re.search(r"\d+", classNum)
#                         if match:
#                             dictFiles[f'class-{int(match.group())}'] = f
#
#             self.numClasses = range(sum(1 for key in dictFiles if "class" in key))
#             self.listRanges = {
#                 'xBin': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['xBin'])),
#                 'holeCount': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['holeCount'])),
#                 'holeTotalCount': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['holeTotalCount'])),
#                 'bin_edges': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['bin_edges'])),
#                 'good_bin': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['goodBin'])),
#                 'good_binTotal': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['good_binTotal'])),
#                 'badParticles': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['badParticles'])),
#                 'totalParticles': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['totalParticles'])),
#                 'stdTotalParticles': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['stdTotalParticles'])),
#                 'percentGood': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['percentGood'])),
#                 'particlesPerHole_bin': np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles['particlesPerHole_bin'])),
#             }
#
#             self.classesList = [c for c, v in dictFiles.items() if "-classes-" in v]
#             print(f'classList: {self.classesList}')
#             for v in self.classesList:
#                 self.listRanges[v] = np.loadtxt(os.path.join(self.protocol._getExtraPath(), dictFiles[v]))
#             self.classesList = sorted(self.classesList, key=lambda x: int(x.split('-')[1]))
#
#             self.classImagesDict = {}
#             if self.protocol.goodClassesOrigin.get() == 0:
#                 goodClasses2d = self.protocol.goodClasses2DRelion.get()
#             else:
#                 totalC = self.protocol.totalClasses2D.get()
#                 goodClasses2d = SetOfClasses2D.create(outputPath=self._getPath(), prefix='_goodC')
#                 goodClasses2d.copyInfo(totalC)
#                 listGood = []
#                 for c in self.protocol.goodClasses2DCryoasses.get().iterItems():
#                     listGood.append(c.getIndex())
#                 enableFunc = lambda cls: cls.getObjId() in listGood
#                 goodClasses2d.appendFromClasses(totalC, filterClassFunc=enableFunc)
#
#
#             for c in goodClasses2d:
#                 path_mrc = c.getRepresentative().getFileName()
#                 classNumber = c.getRepresentative().getIndex()
#                 self.classImagesDict[classNumber] = f"{classNumber}@{path_mrc}"
#
#     def dataManipulation(self):
#         self.matrix = np.vstack([self.listRanges[c] for c in self.classesList])
#         self.xBin = self.listRanges['xBin']
#         self.particles_per_class = self.matrix.sum(axis=1)
#
#         col_sums = self.matrix.sum(axis=0)
#         self.col_sums = np.where(col_sums != 0, col_sums, np.finfo(float).eps)
#         self.percent_matrix = self.matrix / self.col_sums * 100  # each column sums to 100%
#
#     def plotlySetup(self):
#         # === Initialization of Plugin Variables ===
#         self.token = Plugin.getVar(SMARTSCOPE_TOKEN)
#         self.endpoint = Plugin.getVar(SMARTSCOPE_LOCALHOST)
#         self.dataPath = Plugin.getVar(SMARTSCOPE_DATA_SESSION_PATH)
#
#         # === PyClient Setup ===
#         self.pyClient = MainPyClient(self.token, self.endpoint)
#
#         # === Persistent Shape Containers ===
#         self.persistent_shapes_top = []
#         self.persistent_shapes_bottom = []
#
#         # === Histogram Configuration ===
#         bin_width = (self.listRanges['bin_edges'][1] - self.listRanges['bin_edges'][0]) * 0.9
#         n_cols_top = 3
#         n_cols_bottom = 5
#         titles = ["Num holes", "Mean particles per hole", "Percent good particles per hole"]
#         row_heights = [0.3]
#
#         # === Create Top Figure for Histograms ===
#         fig_top = make_subplots(
#             rows=1,
#             cols=n_cols_top,
#             subplot_titles=titles,
#             vertical_spacing=0.05,
#             horizontal_spacing=0.07,
#             row_heights=row_heights
#         )
#         fig_top.update_layout(
#             title_text="Histograms holes and particles",
#             title_font=dict(size=20, color="darkblue", family="Arial, sans-serif"),
#             title_x=0.5,
#             width=1200,
#             height=400,
#             barmode="overlay",
#             bargap=0.05,
#             margin=dict(l=40, r=40, t=80, b=40),
#         )
#
#         listMaxYValues = []
#
#         # === Subplot 1: Holes Count ===
#         fig_top.add_trace(go.Bar(x=self.xBin, y=self.listRanges['holeTotalCount'],
#                                  name="Total holes", marker=dict(color="gray"), width=bin_width), row=1, col=1)
#         fig_top.add_trace(go.Bar(x=self.xBin, y=self.listRanges['holeCount'],
#                                  name="Holes acquired", marker=dict(color="#7d498a"), width=bin_width), row=1, col=1)
#         fig_top.update_xaxes(title="Holes Intensity", range=[min(self.xBin), max(self.xBin)], row=1, col=1)
#         fig_top.update_yaxes(title="Count", title_standoff=2, row=1, col=1)
#         listMaxYValues.append(max(self.listRanges['holeTotalCount']))
#
#         # === Subplot 2: Particles Count ===
#         fig_top.add_trace(go.Bar(x=self.xBin, y=self.listRanges['particlesPerHole_bin'],
#                                  name="Particles per hole mean", marker=dict(color="#7d498a",
#                                                                     pattern_shape=".",
#                                                                     pattern_fgcolor="rgb(196, 230, 200)",
#                                                                     pattern_size=7), width=bin_width), row=1, col=2)
#         fig_top.update_xaxes(title="Holes Intensity", range=[min(self.xBin), max(self.xBin)], row=1, col=2)
#         fig_top.update_yaxes(title="Particles per hole", title_standoff=2, row=1, col=2)
#         listMaxYValues.append(max(self.listRanges['particlesPerHole_bin']))
#
#         # === Subplot 3: Percent Good ===
#         fig_top.add_trace(go.Bar(x=self.xBin, y=self.listRanges['percentGood'] * 100,
#                          name="Percent good particles", marker=dict(color="rgba(0,150,0,0.6)"), width=bin_width), row=1,  col=3)
#         fig_top.update_xaxes(title="Holes Intensity", range=[min(self.xBin), max(self.xBin)], row=1, col=3)
#         fig_top.update_yaxes(title="Percent good particles", title_standoff=2,  range=[0, 100], row=1, col=3)
#         listMaxYValues.append(100)
#
#
#         # === Create Bottom Figure for 2D Class Distribution ===
#         n_classes = len(self.classesList)
#         n_rows = math.ceil(n_classes / n_cols_bottom)
#
#         indexClass = [(i, self.classesList[i], np.sum(self.particles_per_class[i])) for i in range(len(self.classesList))]
#         indexClass_sort = sorted(indexClass, key=lambda x: x[2], reverse=True)
#         titles = [cls for i, cls, suma in indexClass_sort]
#         fig_bottom = make_subplots(
#             subplot_titles=titles,
#             rows=n_rows,
#             cols=n_cols_bottom,
#             vertical_spacing=0.1,
#             horizontal_spacing=0.03
#         )
#         fig_bottom.update_layout(
#             title_text="Particles distributions by 2DClass",
#             title_font=dict(size=20, color="darkblue", family="Arial, sans-serif"),
#             title_x=0.5,
#             width=1200,
#             height=230 * n_rows,
#             barmode="overlay",
#             bargap=0.05,
#             margin=dict(l=40, r=40, t=100, b=100),
#             showlegend=False,
#         )
#
#         ymax_global = np.nanmax(self.percent_matrix)
#
#         # === Loop Through Classes and Add Subplots ===
#
#
#         for i, element in enumerate(indexClass_sort):
#             indexClass = element[0]
#             cls = element[1]
#
#         # for i, cls in enumerate(self.classesList):
#             row = (i // n_cols_bottom) + 1
#             col = (i % n_cols_bottom) + 1
#             listMaxYValues.append(np.nanmax(self.percent_matrix[indexClass]))
#             class_idx = int(cls.split('-')[1])
#             img_ref = self.classImagesDict[class_idx]
#
#             # === Load and Normalize Class Image ===
#             if img_ref:
#                 idx, path_mrc = img_ref.split('@')
#                 idx = int(idx)
#                 with mrcfile.open(path_mrc) as mrc:
#                     idx = idx % mrc.data.shape[0]
#                     img_data = mrc.data[idx - 1]
#
#                 img_norm = 255 * (img_data - img_data.min()) / (img_data.ptp() + 1e-6)
#                 img_norm = img_norm.astype(np.uint8)
#                 img_pil = PILImage.fromarray(img_norm)
#
#                 # === Create Circular Mask ===
#                 w, h = img_pil.size
#                 mask = PILImage.new("L", (w, h), 0)
#                 draw = ImageDraw.Draw(mask)
#                 draw.ellipse((0, 0, w, h), fill=255)
#
#                 # === Apply Mask and Encode Image ===
#                 img_circular = PILImage.new("RGBA", (w, h), (0, 0, 0, 0))
#                 img_circular.paste(img_pil, (0, 0), mask=mask)
#                 buffer = io.BytesIO()
#                 img_circular.save(buffer, format="PNG")
#                 encoded = base64.b64encode(buffer.getvalue()).decode()
#
#                 # === Add Annotation and Bar Plot ===
#                 fig_bottom.add_annotation(
#                     text=f"N = {round(np.sum(self.particles_per_class[indexClass] / 1000), 1)}K",
#                     xref=f"x{row}{col} domain",
#                     yref=f"y{row}{col} domain",
#                     x=0.95, y=0.95, showarrow=False,
#                     row=row, col=col,
#                     font=dict(color="black", size=12),
#                     bgcolor="rgba(100,100,100,0.7)",
#                     bordercolor="gray", borderwidth=2, borderpad=5,
#                 )
#                 fig_bottom.add_trace(go.Bar(
#                     x=self.xBin,
#                     y=self.percent_matrix[indexClass],
#                     name=f"Class-{class_idx}",
#                     marker=dict(color="rgba(0,150,0,0.6)"),
#                     width=bin_width
#                 ), row=row, col=col)
#                 fig_bottom.update_yaxes(showgrid=False, row=row, col=col)
#                 if col == 1:
#                     fig_bottom.update_yaxes(title="Percentage (%)", row=row, col=col)
#
#                 # === Set Y-Axis Range for All Subplots ===
#                 for j in range(len(self.classesList)):
#                     row = (j // n_cols_bottom) + 1
#                     col = (j % n_cols_bottom) + 1
#                     fig_bottom.update_yaxes(range=[0, ymax_global], row=row, col=col)
#
#                 # === Add Image Overlay to Subplot ===
#                 subplot_num = i + 1
#                 xref_val = 'x domain' if subplot_num == 1 else f'x{subplot_num} domain'
#                 yref_val = 'y domain' if subplot_num == 1 else f'y{subplot_num} domain'
#                 fig_bottom.add_layout_image(
#                     dict(
#                         source=f"data:image/png;base64,{encoded}",
#                         xref=xref_val, yref=yref_val,
#                         x=0.05, y=0.95,
#                         sizex=0.35, sizey=0.5,
#                         xanchor="left", yanchor="top",
#                         sizing="stretch", opacity=0.9,
#                         layer="above"
#                     )
#                 )
#         # === Dash App Initialization ===
#         x_min = min(self.xBin)
#         x_max = max(self.xBin)
#         x_minRound = int(x_min) - (int(x_min) % 10)
#
#         app = Dash(__name__)
#         app.title = "Scipion-em-Smartscope"
#
#         # === Controls Panel Layout ===
#         controls_div = html.Div([
#             html.Label("Intensity (ice-thickness) range to select",
#                        style={
#                            'font-size': '20px',
#                            'color': 'darkblue',
#                            'margin-bottom': '5px',
#                            'display': 'block'
#                        }),
#             html.Div([
#                 html.A(
#                     html.Button(
#                         "Open Smartscope session",
#                         id='smartscope-button',
#                         n_clicks=0,
#                         style={
#                             'background-color': '#6A6A6A',
#                             'color': 'white',
#                             'font-weight': 'bold',
#                             'padding': '10px 20px',
#                             'border-radius': '8px',
#                             'border': 'none',
#                             'box-shadow': '2px 2px 5px rgba(0,0,0,0.3)',
#                             'cursor': 'pointer'
#                         }
#                     ),
#                     href=self.urlSmartscope,
#                     target="_blank"
#                 ),
#                 html.Div([
#                     dcc.RangeSlider(
#                         id='x-range-slider',
#                         min=int(x_min),
#                         max=int(x_max),
#                         step=1,
#                         value=[x_minRound, int(x_max)],
#                         marks={x_minRound: str(x_minRound), int(x_max): str(int(x_max))},
#                         tooltip={"placement": "top", "always_visible": True}
#                     )
#                 ], style={'width': '600px'}),
#                 html.Button(
#                     "Apply to Smartscope",
#                     id='apply-button',
#                     n_clicks=0,
#                     style={
#                         'background-color': '#007BFF',
#                         'color': 'rgba(255, 228, 196, 1)',
#                         'font-weight': 'bold',
#                         'padding': '10px 20px',
#                         'border-radius': '8px',
#                         'border': 'none',
#                         'box-shadow': '2px 2px 5px rgba(0,0,0,0.3)',
#                         'cursor': 'pointer'
#                     }
#                 )
#             ], style={'width': '100%', 'display': 'flex', 'flex-direction': 'row', 'align-items': 'center'}),
#             html.Div([
#                 html.Button(
#                     "Check the current Intensity Range on Smartscope session",
#                     id='apply-Checkbutton',
#                     n_clicks=0,
#                     style={
#                         'background-color': 'rgba(255, 228, 196, 0.5)',
#                         'color': '#8B4513',
#                         'font-weight': 'bold',
#                         'padding': '10px 20px',
#                         'border-radius': '8px',
#                         'border': 'none',
#                         'box-shadow': '2px 2px 5px rgba(0,0,0,0.3)',
#                         'cursor': 'pointer'
#                     }
#                 )
#             ], style={'display': 'flex', 'margin-top': '5px', 'gap': '20px', 'flex-direction': 'row',
#                       'justify-content': 'center'})
#         ], style={'display': 'flex', 'flex-direction': 'column', 'align-items': 'center', 'gap': '15px'})
#
#         # === Load and Encode Logos ===
#         smartscope_icon = Path(__file__).parent / '../icon.png'
#         scipion_icon = Path(__file__).parent / '../objects/scipion_logo_normal.png'
#         encoded_image_smartscope = base64.b64encode(smartscope_icon.read_bytes()).decode()
#         encoded_image_scipion = base64.b64encode(scipion_icon.read_bytes()).decode()
#
#         # === App Layout Definition ===
#         app.layout = html.Div([
#             html.Div([
#                 html.Div([
#                     html.Img(src=f"data:image/png;base64,{encoded_image_smartscope}",
#                              style={'height': '50px', 'margin-bottom': '10px'}),
#                     html.Img(src=f"data:image/png;base64,{encoded_image_scipion}", style={'height': '50px'}),
#                 ]),
#                 html.Div([
#                     html.Div(f"Scipion project: {self._project.getShortName()}"),
#                     *[html.Div(line) for line in self.sessionDetails.split('\n')]
#                 ], style={'font-size': '14px'}),
#             ], style={
#                 'display': 'flex',
#                 'flex-direction': 'row',
#                 'align-items': 'center',
#                 'padding': '10px',
#             }),
#
#             # === Top Graph Display ===
#             dcc.Graph(
#                 id='graph-top',
#                 figure=fig_top,
#                 style={'margin-bottom': '20px'}
#             ),
#             dcc.Loading(
#                 id='loading-overlay',
#                 type='circle',
#                 children=html.Div(),  # vacío, solo para activar el spinner
#                 style={
#                     'position': 'absolute',
#                     'top': '70%',
#                     'left': '50%',
#                     'transform': 'translate(-50%, -50%) scale(2)',
#                     'zIndex': '10'
#                 }
#             )        ,    # === Controls Panel ===
#             controls_div,
#
#             # === Bottom Graph Display ===
#             dcc.Graph(
#                 id='graph-bottom',
#                 figure=fig_bottom
#             )
#
#         ], style={
#             'display': 'flex',
#             'flex-direction': 'column',
#             'align-items': 'center',
#             'width': '100%'
#         })
#
#         # === Callback: Highlight Area on Graphs ===
#         @app.callback(
#             Output('graph-top', 'figure'),
#             Output('graph-bottom', 'figure'),
#             Output('loading-overlay', 'children'),
#             Input('apply-button', 'n_clicks'),
#             Input('apply-Checkbutton', 'n_clicks'),
#             Input('x-range-slider', 'value'),
#         )
#         # === Callback Function: Update Highlighted Range on Graphs ==
#         def update_highlight(n_apply, n_check, x_range):
#             triggered_id = dash.ctx.triggered_id
#             print(f"Range selected: {x_range}")
#
#             # Create fresh copies of the figures
#             new_fig_top = go.Figure(fig_top)
#             new_fig_bottom = go.Figure(fig_bottom)
#
#             # Retrieve existing shapes from layout
#             existing_shapes_top = list(new_fig_top.layout.shapes) if "shapes" in new_fig_top.layout else []
#             existing_shapes_bottom = list(new_fig_bottom.layout.shapes) if "shapes" in new_fig_bottom.layout else []
#
#             # Add persistent shapes stored from previous interactions
#             existing_shapes_top += self.persistent_shapes_top
#             existing_shapes_bottom += self.persistent_shapes_bottom
#
#             # === Case: Slider is being moved (Preview Mode) ===
#             if triggered_id == 'x-range-slider':
#                 # Add dashed vertical lines to top figure subplots
#                 for i in range(1, 4):
#                     existing_shapes_top.append(dict(
#                         type="line",
#                         xref=f"x{i}", yref=f"y{i}",
#                         x0=x_range[0], x1=x_range[0],
#                         y0=0, y1=listMaxYValues[i - 1],
#                         line=dict(color='#007BFF', width=2.5, dash="dash")
#                     ))
#                     existing_shapes_top.append(dict(
#                         type="line",
#                         xref=f"x{i}", yref=f"y{i}",
#                         x0=x_range[1], x1=x_range[1],
#                         y0=0, y1=listMaxYValues[i - 1],
#                         line=dict(color='#007BFF', width=2.5, dash="dash")
#                     ))
#
#                 # Add dashed vertical lines to bottom figure subplots
#                 for i in range(1, n_classes + 1):
#                     existing_shapes_bottom.append(dict(
#                         type="line",
#                         xref=f"x{i}", yref=f"y{i}",
#                         x0=x_range[0], x1=x_range[0],
#                         y0=0, y1=np.nanmax(self.percent_matrix),
#                         line=dict(color='#007BFF', width=2.5, dash="dash")
#                     ))
#                     existing_shapes_bottom.append(dict(
#                         type="line",
#                         xref=f"x{i}", yref=f"y{i}",
#                         x0=x_range[1], x1=x_range[1],
#                         y0=0, y1=np.nanmax(self.percent_matrix),
#                         line=dict(color='#007BFF', width=2.5, dash="dash")
#                     ))
#
#             # === Case: "Apply" button clicked (Save Range) ===
#             elif triggered_id == 'apply-button':
#                 print(f'Button clicked: Range: {x_range}')
#                 self.settingRangeSmartscope(x_range[0], x_range[1])
#                 existing_shapes_top, existing_shapes_bottom = applyCheckButton(existing_shapes_top, existing_shapes_bottom)
#
#             # === Case: "Check" button clicked (Display Saved Range) ===
#             elif triggered_id == 'apply-Checkbutton':
#                 existing_shapes_top, existing_shapes_bottom = applyCheckButton(existing_shapes_top, existing_shapes_bottom)
#
#             # === Update figures with new shapes ===
#             new_fig_top.update_layout(shapes=existing_shapes_top)
#             new_fig_bottom.update_layout(shapes=existing_shapes_bottom)
#
#             return new_fig_top, new_fig_bottom, html.Div()
#
#         def applyCheckButton(existing_shapes_top, existing_shapes_bottom):
#             ranges = self.collectingRangeSmartscope()
#             self.persistent_shapes_top.clear()
#             self.persistent_shapes_bottom.clear()
#             # Add solid lines to top figure subplots
#             for i in range(1, 4):
#                 for x_val in ranges:
#                     shape = dict(
#                         type="line",
#                         xref=f"x{i}", yref=f"y{i}",
#                         x0=x_val, x1=x_val,
#                         y0=0, y1=listMaxYValues[i - 1],
#                         fillcolor="rgba(255, 228, 196, 0.5)",
#                         line=dict(color='#8B4513', width=2.5, dash="solid"),
#                     )
#                     self.persistent_shapes_top.append(shape)
#                     existing_shapes_top.append(shape)
#
#             # Add solid lines to bottom figure subplots
#             for i in range(1, n_classes + 1):
#                 for x_val in ranges:
#                     shape = dict(
#                         type="line",
#                         xref=f"x{i}", yref=f"y{i}",
#                         x0=x_val, x1=x_val,
#                         y0=0, y1=np.nanmax(self.percent_matrix),
#                         fillcolor="rgba(255, 228, 196, 0.5)",
#                         line=dict(color='#8B4513', width=2.5, dash="solid"),
#                     )
#                     self.persistent_shapes_bottom.append(shape)
#                     existing_shapes_bottom.append(shape)
#
#             return existing_shapes_top, existing_shapes_bottom
#
#
#         # === Launch Dash Server in Background ===
#         def open_browser():
#             # Open the Dash app in the default web browser
#             webbrowser.open("http://127.0.0.1:8050/")
#
#         def run_dash():
#             # Start the Dash server without reloading
#             app.run_server(debug=False, port=8050, use_reloader=False)
#
#         # Start Dash server in a background thread and open browser after 1 second
#         threading.Thread(target=run_dash, daemon=True).start()
#         threading.Timer(1, open_browser).start()
#         print("Server Dash running: http://127.0.0.1:8050/")
#
#         # === Retrieve Intensity Range from Smartscope ===
#
#     def collectingRangeSmartscope(self):
#         for i, grid in enumerate(self.gridsList):
#             gridID = self.gridsIdList[i]
#             self.info(f'\n -Posting Back to Smartscope Grid: grid: {gridID}')
#
#             # Request current intensity range from Smartscope
#             status, currentRange = self.pyClient.getRangeOfIntensityGrid(gridID, magLevel='square', devel=True)
#             currentMinRange, currentMaxRange = currentRange['low_limit'], currentRange['high_limit']
#             print(f'status: {status}, currentRange: {currentMinRange, currentMaxRange}')
#
#             if status:
#                 return int(currentMinRange), int(currentMaxRange)
#
#     # === Set Intensity Range in Smartscope ===
#     def settingRangeSmartscope(self, LowI, hightI):
#         print(f'Setting Intensity range to smartscope: {LowI} - {hightI}')
#
#         for i, grid in enumerate(self.gridsList):
#             gridID = self.gridsIdList[i]
#
#             # Post new intensity range to Smartscope
#             self.pyClient.postRangeIntensity(ID=gridID, data={"low_limit": LowI, "high_limit": hightI})
#             time.sleep(10)  # Wait for Smartscope to process the update
#
#             # Confirm the range was correctly set
#             status, currentRange = self.pyClient.getRangeOfIntensityGrid(gridID, magLevel='square', devel=True)
#             if status and currentRange['low_limit'] == LowI and currentRange['high_limit'] == hightI:
#                 return True
#             else:
#                 return False
#

class SmartscopeFeedbackInteractive(ProtocolViewer):

    _label = 'viewer feedback holes in micrographs particles and classes'
    _environments = [DESKTOP_TKINTER, WEB_DJANGO]
    _targets = [smartscopeFeedback]

    def _defineParams(self, form):
        form.addSection(label='Visualization')
        group = form.addGroup('Holes')
        group.addParam('visualizeBestHolesWithParticles', LabelParam,
                       label="Visualize best holes by good particles",
                       help="")
        group2 = form.addGroup('Statistics')
        group2.addParam('interactiveClassHoles', LabelParam,
                       label="Distribution of micrographs, particles and good particles ice-thickness",
                       help="Distribution of micrographs, particles and good particles by intensity hole (ice-thickness)")

    def _getVisualizeDict(self):
        return {
                 'visualizeBestHolesWithParticles': self._visualizeBestHoles,
                 'interactiveClassHoles': self._interactiveHole,
                }

    def _visualizeBestHoles(self, e=None):
        views = []
        # Output name depends on the protocol mode/version
        holes = None
        for name in ('SetOfBestHoles', 'SetOfHolesPass', 'SetOfHoles'):
            holes = getattr(self.protocol, name, None)
            if holes is not None:
                break
        if holes is None:
            views.append(self.errorMessage('No holes output found in this protocol.'))
            return views
        # An empty set leaves a 0-byte sqlite (no tables) until holes are written
        fn = holes.getFileName()
        if not os.path.exists(fn) or os.path.getsize(fn) == 0:
            views.append(self.infoMessage('The holes output (%s) is still empty: the protocol '
                                          'has not generated any hole yet.' % fn))
            return views
        labels = ('_pngDir _hole_id _grid_id _goodParticles _badParticles _totalParticles _meanLocalIntensity')
        views.append(ObjectView(self._project,
                                holes.strId(),
                                holes.getFileName(),
                                viewParams={VISIBLE: labels,
                                            RENDER: '_rawDir',
                                            SORT_BY: labels}))
        return views

    def _interactiveHole_empty(self, e=None):
        # === Initialization of Plugin Variables ===
        self.token = Plugin.getVar(SMARTSCOPE_TOKEN)
        self.endpoint = Plugin.getVar(SMARTSCOPE_LOCALHOST)
        self.dataPath = Plugin.getVar(SMARTSCOPE_DATA_SESSION_PATH)

        # === PyClient Setup ===
        self.pyClient = MainPyClient(self.token, self.endpoint)

        # === Persistent Shape Containers ===
        self.persistent_shapes_top = []
        self.persistent_shapes_bottom = []

        app = Dash(__name__)
        app.title = "Scipion-em-Smartscope"


        # === Launch Dash Server in Background ===
        def open_browser():
            # Open the Dash app in the default web browser
            webbrowser.open("http://127.0.0.1:8050/")

        def run_dash():
            # Start the Dash server without reloading
            app.run_server(debug=False, port=8050, use_reloader=False)

        # Start Dash server in a background thread and open browser after 1 second
        threading.Thread(target=run_dash, daemon=True).start()
        threading.Timer(1, open_browser).start()
        print("Server Dash running: http://127.0.0.1:8050/")

    def _interactiveHole(self, json_path):
        # ============================================================
        # Load JSON data
        # ============================================================
        #
        # with open(json_path, "r") as f:
        #     data = json.load(f)
        import glob

        path = os.path.join(self.protocol._getExtraPath(), f"{TO_PLOT_JSON}*")
        files = glob.glob(path)
        with open(os.path.join(self.protocol._getExtraPath(), 'sessionDetails.txt'), 'r') as fi:
            session_details = fi.read()
        if files:
            with open(files[0], "r") as f:
                data = json.load(f)

            bin_labels = data["bin_labels"]
            n_bins = len(bin_labels)

            # Extract interval boundaries
            bin_edges = []

            for label in bin_labels:
                start, end = label.split("-")
                bin_edges.append((float(start), float(end)))

            # Numeric center of each bin
            bin_centers = [(start + end) / 2 for start, end in bin_edges]

            # All boundaries for X axis
            x_ticks = [bin_edges[0][0]] + [end for start, end in bin_edges]

            # ============================================================
            # Common configuration
            # ============================================================

            title_font = dict(
                size=18,
                color="darkblue",
                family="Arial, sans-serif"
            )

            common_layout = dict(
                template="plotly_white",
                font=dict(family="Arial, sans-serif", size=12),
                margin=dict(l=55, r=25, t=75, b=90),
                bargap=0.15,
                hovermode="x unified",
                autosize=True,
            )

            def validate_data(values, name):
                """Check that the number of values matches bin_labels."""

                if values is None:
                    return False

                if len(values) != n_bins:
                    print(
                        f"WARNING: {name} has {len(values)} values, "
                        f"but bin_labels has {n_bins}."
                    )
                    return False

                return True

            def create_figure(title, y_title, height=400):

                fig = go.Figure()

                fig.update_layout(
                    title=dict(
                        text=title,
                        font=title_font,
                        x=0.5
                    ),
                    height=height,
                    **common_layout
                )

                fig.update_xaxes(
                    title="Mean Hole Intensity",
                    tickmode="array",
                    tickvals=x_ticks,
                    ticktext=[str(int(x)) for x in x_ticks],
                    range=[x_ticks[0], x_ticks[-1]]
                )

                fig.update_yaxes(title=y_title)

                return fig

            # ============================================================
            # Shared class colors for C and C2
            # ============================================================

            class_palette = [
                "#4E79A7",  # Blue
                "#F28E2B",  # Orange
                "#59A14F",  # Green
                "#E15759",  # Red
                "#B07AA1",  # Purple
                "#76B7B2",  # Teal
                "#EDC948",  # Yellow
                "#FF9DA7",  # Pink
                "#9C755F",  # Brown
                "#BAB0AC",  # Gray

                "#2F4B7C",  # Dark blue
                "#A05195",  # Dark purple
                "#D45087",  # Magenta
                "#665191",  # Violet
                "#00876C",  # Dark green
                "#7A9E9F",  # Blue gray
                "#C17C3A",  # Ochre
                "#6B8E23",  # Olive
                "#8C564B",  # Brick brown
                "#7F7FBC"  # Periwinkle
            ]

            def class_sort_key(class_id):
                return (
                    int(class_id) if str(class_id).isdigit() else float("inf"),
                    str(class_id)
                )

            # Get all class IDs from both graphs
            section_C = data.get("C_GoodPartPercentClass", {})

            class_data_C = section_C.get("class_share_per_bin_percentages")

            if not class_data_C:
                class_data_C = section_C.get("class_good_percentages", {})

            class_data_C2 = section_C.get("class_good_count", {})

            all_class_ids = sorted(
                set(class_data_C.keys()) | set(class_data_C2.keys()),
                key=class_sort_key
            )

            # One color per class, shared by C and C2
            class_colors = {
                str(class_id): class_palette[i % len(class_palette)]
                for i, class_id in enumerate(all_class_ids)
            }

            # ============================================================
            # A1 - Micrographs pass
            # ============================================================

            def create_A1():

                section = data.get("A1_micPass")

                if not section:
                    return None

                percentages = section.get("percentPass")
                acquired = section.get("acquired_counts")
                passed = section.get("pass_counts")
                labels = section.get("bar_labels")

                if not validate_data(percentages, "A1.percentPass"):
                    return None

                customdata = None

                if (
                    validate_data(acquired, "A1.acquired_counts")
                    and validate_data(passed, "A1.pass_counts")
                ):
                    customdata = np.column_stack((passed, acquired))


                fig = create_figure(
                    "A1 - Micrographs pass filter<br>Transparency by number of micrographs",
                    "Micrographs pass (%)"
                )

                # Assign transparency based on the number of acquired micrographs
                if validate_data(acquired, "A1.acquired_counts"):
                    max_acquired = max(acquired) if acquired else 0

                    if max_acquired > 0:
                        thresholds = [
                            max_acquired * 0.34,
                            max_acquired * 0.67,
                        ]

                        opacities = []
                        for count in acquired:
                            if count <= thresholds[0]:
                                opacities.append(0.30)
                            elif count <= thresholds[1]:
                                opacities.append(0.65)
                            else:
                                opacities.append(1.0)

                        colors = [
                            f"rgba(125, 73, 138, {opacity})"
                            for opacity in opacities
                        ]
                    else:
                        colors = ["rgba(125, 73, 138, 0.25)"] * len(acquired)
                else:
                    colors = "#7d498a"


                fig.add_trace(go.Bar(
                    x=bin_centers,
                    y=percentages,
                    name="Percent micrographs pass the filter",
                    marker=dict(color=colors),
                    text=[
                        label if value != 0 else ""
                        for label, value in zip(labels, percentages)
                    ] if validate_data(labels, "A1.bar_labels") else None,
                    textposition="outside",
                    customdata=customdata,
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        "Pass: %{y:.2f}%<br>"
                        "Passed / acquired: %{customdata[0]} / "
                        "%{customdata[1]}"
                        "<extra></extra>"
                    ) if customdata is not None else
                    "<b>%{x}</b><br>Pass: %{y:.2f}%<extra></extra>"
                ))

                fig.update_yaxes(range=[0, 110])

                return fig

            # ============================================================
            # A2 - Particle count
            # ============================================================

            def create_A2():

                section_A1 = data.get("A1_micPass")
                passed = section_A1.get("pass_counts") if section_A1 else None

                section = data.get("A2_partCount")
                if not section:
                    return None
                means = section.get("particle_means")
                stds = section.get("particle_stds")

                if not validate_data(means, "A2.particle_means"):
                    return None

                stds_valid = validate_data(stds, "A2.particle_stds")

                error_y = None

                if stds_valid:
                    error_y = dict(
                        type="data",
                        array=stds,
                        visible=True,
                        thickness=1.5,
                        width=4
                    )

                fig = create_figure(
                    "A2 - Mean particles per micrograph<br>Transparency by number of micrographs pass filters",
                    "Mean number of particles"
                )

                # Assign transparency based on the number of acquired micrographs
                if validate_data(passed, "A1.pass_count"):
                    max_acquired = max(passed) if passed else 0

                    if max_acquired > 0:
                        thresholds = [
                            max_acquired * 0.34,
                            max_acquired * 0.67,
                        ]

                        opacities = []
                        for count in passed:
                            if count <= thresholds[0]:
                                opacities.append(0.30)
                            elif count <= thresholds[1]:
                                opacities.append(0.65)
                            else:
                                opacities.append(1.0)

                        colors = [
                            f"rgba(125, 73, 138, {opacity})"
                            for opacity in opacities
                        ]
                    else:
                        colors = ["rgba(125, 73, 138, 0.25)"] * len(passed)
                else:
                    colors = "#7d498a"



                fig.add_trace(go.Bar(
                    x=bin_centers,
                    y=means,
                    name="Mean particles",
                    marker=dict(
                        color=colors,
                        pattern_shape=".",
                        pattern_fgcolor="#D3D3D3",
                        pattern_size=7
                    ),
                    error_y=error_y,
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        "Mean: %{y:.2f}<extra></extra>"
                    )
                ))

                # Calculate the maximum including error bars
                means_array = np.asarray(means, dtype=float)

                if stds_valid:
                    stds_array = np.asarray(stds, dtype=float)
                else:
                    stds_array = np.zeros(len(means_array))

                upper_values = means_array + stds_array
                finite_values = upper_values[np.isfinite(upper_values)]

                y_max = float(np.max(finite_values)) if len(finite_values) else 1.0

                if y_max <= 0:
                    y_max = 1.0

                fig.update_yaxes(
                    range=[0, y_max * 1.1],
                    autorange=False
                )

                return fig

            # ============================================================
            # A3 - Good particle percentage
            # ============================================================

            def create_A3():

                section = data.get("A3_GoodPartPercent")

                if not section:
                    return None

                percentages = section.get("good_percentages")
                good = section.get("good_counts")
                bad = section.get("bad_counts")
                total = section.get("total_counts")
                labels = section.get("bar_labels")

                if not validate_data(percentages, "A3.good_percentages"):
                    return None

                customdata = None

                if (
                    validate_data(good, "A3.good_counts")
                    and validate_data(bad, "A3.bad_counts")
                    and validate_data(total, "A3.total_counts")
                ):
                    customdata = np.column_stack((good, bad, total))

                fig = create_figure(
                    "A3 - Good particles percentage<br>Transparency by number of micrographs",
                    "Good particles (%)"
                )

                # Assign transparency based on the total number of particles
                if validate_data(total, "A3.total_counts"):
                    max_total = max(total) if total else 0

                    if max_total > 0:
                        thresholds = [
                            max_total * 0.34,
                            max_total * 0.67,
                        ]

                        opacities = []
                        for count in total:
                            if count <= thresholds[0]:
                                opacities.append(0.30)
                            elif count <= thresholds[1]:
                                opacities.append(0.65)
                            else:
                                opacities.append(1.0)

                        colors = [
                            f"rgba(0, 150, 0, {opacity})"
                            for opacity in opacities
                        ]
                    else:
                        colors = ["rgba(0, 150, 0, 0.25)"] * len(total)
                else:
                    colors = "rgba(0,150,0,0.65)"

                fig.add_trace(go.Bar(
                    x=bin_centers,
                    y=percentages,
                    name="Good particles",
                    marker=dict(color=colors),
                    text=[
                        label if value != 0 else ""
                        for label, value in zip(labels, percentages)
                    ] if validate_data(labels, "A3.bar_labels") else None,
                    textposition="outside",
                    customdata=customdata,
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        "Good particles: %{y:.2f}%<br>"
                        "Good: %{customdata[0]}<br>"
                        "Bad: %{customdata[1]}<br>"
                        "Total: %{customdata[2]}"
                        "<extra></extra>"
                    ) if customdata is not None else
                    "<b>%{x}</b><br>Good: %{y:.2f}%<extra></extra>"
                ))

                fig.update_yaxes(range=[0, 110])

                return fig

            # ============================================================
            # C - Good particle percentage by 2D class
            # ============================================================

            if class_data_C:
                # ============================================================
                # C - Good particle distribution by 2D class
                # ============================================================
                class_images = self._getClassImages()

                section_C = data.get("C_GoodPartPercentClass", {})

                class_data_percent = section_C.get("class_share_per_bin_percentages")

                if not class_data_percent:
                    class_data_percent = section_C.get("class_good_percentages", {})

                if section_C.get("class_share_per_bin_percentages"):
                    c_y_max = 100
                else:
                    c_y_max = max(
                        max(values)
                        for values in class_data_percent.values()
                        if values
                    ) if class_data_percent else 100

                c_y_max *= 1.05


            def create_C(selected_class=None):

                section = data.get("C_GoodPartPercentClass")

                if not section:
                    return None

                # --------------------------------------------------------
                # Percentage data
                # --------------------------------------------------------

                class_data = section.get("class_share_per_bin_percentages")

                if not class_data:
                    class_data = section.get("class_good_percentages", {})

                if not class_data:
                    return None

                # --------------------------------------------------------
                # Selected class: percentage distribution
                # --------------------------------------------------------

                if selected_class is not None:

                    class_id = str(selected_class)

                    values = class_data.get(class_id)

                    if values is None:
                        print(f"WARNING: Class {class_id} not found in percentage data.")
                        return None

                    if not validate_data(values, f"C.class_percentages[{class_id}]"):
                        return None

                    color = class_colors[class_id]

                    fig = create_figure(
                        f"C - Good particles distribution: Class {class_id}",
                        "Good particles per class (%)",
                        height=550
                    )

                    fig.add_trace(go.Scatter(
                        x=bin_centers,
                        y=values,
                        name=f"Class {class_id}",
                        mode="lines",
                        line=dict(
                            width=1,
                            color=color,
                            shape="spline"
                        ),
                        fill="tozeroy",
                        fillcolor=color,
                        showlegend=False,
                        hovertemplate=(
                            f"<b>Class {class_id}</b><br>"
                            "Mean Hole Intensity: %{x}<br>"
                            "Percentage: %{y:.2f}%"
                            "<extra></extra>"
                        )
                    ))

                    if section.get("class_share_per_bin_percentages"):
                        fig.update_yaxes(range=[0, 100])
                    else:
                        fig.update_yaxes(rangemode="tozero")

                    return fig, [class_id], class_colors, class_images

                # --------------------------------------------------------
                # All classes
                # --------------------------------------------------------

                y_title = "Good particles per class (%)"

                chart_title = "C - Good particles distribution by 2D class"

                if not section.get("class_share_per_bin_percentages"):
                    y_title = "Percentage within each class (%)"
                    chart_title = "C - Good particles distribution across bins by 2D class"

                fig = create_figure(
                    chart_title,
                    y_title,
                    height=550
                )

                class_ids = sorted(class_data.keys(), key=class_sort_key)
                valid_class_ids = []

                for class_id in class_ids:

                    values = class_data[class_id]

                    if not validate_data(values, f"C.class_{class_id}"):
                        continue

                    color = class_colors[str(class_id)]
                    valid_class_ids.append(class_id)

                    fig.add_trace(go.Scatter(
                        x=bin_centers,
                        y=values,
                        name=f"Class {class_id}",
                        mode="lines",
                        stackgroup="one",
                        showlegend=False,
                        opacity=0.85,
                        line=dict(
                            width=0.5,
                            color=color,
                            shape="spline"
                        ),
                        fillcolor=color,
                        hovertemplate=(
                            f"<b>Class {class_id}</b><br>"
                            "Mean Hole Intensity: %{x}<br>"
                            "Percentage: %{y:.2f}%"
                            "<extra></extra>"
                        )
                    ))

                fig.update_layout(
                    hovermode="x unified",
                    showlegend=False
                )

                if section.get("class_share_per_bin_percentages"):
                    fig.update_yaxes(range=[0, 100])

                return fig, valid_class_ids, class_colors, class_images
            # ============================================================
            # C2 - Absolute number of good particles by 2D class
            # ============================================================

            def create_C2(selected_class=None):

                section = data.get("C_GoodPartPercentClass", {})
                class_data = section.get("class_good_count", {})

                if not class_data:
                    return None

                # --------------------------------------------------------
                # Selected class: show only its area
                # --------------------------------------------------------

                if selected_class is not None:

                    values = class_data.get(str(selected_class))

                    if not validate_data(values, f"C2.class_good_count[{selected_class}]"):
                        return None

                    color = class_colors[str(selected_class)]

                    fig = create_figure(
                        f"C2 - Total good particles: Class {selected_class}",
                        "Number of good particles",
                        height=550
                    )

                    fig.add_trace(go.Scatter(
                        x=bin_centers,
                        y=values,
                        name=f"Class {selected_class}",
                        mode="lines",
                        stackgroup="one",
                        line=dict(
                            color=color,
                            width=1,
                            shape="spline"
                        ),
                        fillcolor=color,
                        showlegend=False,
                        hovertemplate=(
                            f"<b>Class {selected_class}</b><br>"
                            "Bin: %{x}<br>"
                            "Particles: %{y:,.0f}"
                            "<extra></extra>"
                        )
                    ))

                    fig.update_yaxes(rangemode="tozero")

                    return fig, [str(selected_class)], class_colors, {}

                # --------------------------------------------------------
                # All classes
                # --------------------------------------------------------

                fig = create_figure(
                    "C2 - Total good particles by 2D class",
                    "Number of good particles",
                    height=550
                )

                class_ids = sorted(
                    class_data.keys(),
                    key=class_sort_key
                )

                valid_class_ids = []

                for class_id in class_ids:

                    values = class_data[class_id]

                    if not validate_data(values, f"C2.class_good_count[{class_id}]"):
                        continue

                    color = class_colors[str(class_id)]
                    valid_class_ids.append(class_id)

                    fig.add_trace(go.Scatter(
                        x=bin_centers,
                        y=values,
                        mode="lines",
                        name=f"Class {class_id}",
                        stackgroup="one",
                        line=dict(
                            color=color,
                            width=1,
                            shape="spline"
                        ),
                        fillcolor=color,
                        showlegend=False,
                        hovertemplate=(
                            f"<b>Class {class_id}</b><br>"
                            "Bin: %{x}<br>"
                            "Particles: %{y:,.0f}"
                            "<extra></extra>"
                        )
                    ))

                fig.update_layout(
                    hovermode="x unified",
                    showlegend=False
                )

                fig.update_yaxes(rangemode="tozero")

                return fig, valid_class_ids, class_colors, {}

            # ============================================================
            # Create available figures
            # ============================================================

            graph_creators = [
                ("A1", create_A1),
                ("A2", create_A2),
                ("A3", create_A3),
                ("C", create_C),
                ("C2", create_C2)
            ]

            figures = {}

            # Shared legend information
            class_legend_ids = []
            class_legend_images = {}

            for name, creator in graph_creators:

                try:
                    result = creator()

                    if result is not None:

                        if name in ("C", "C2"):

                            figure, class_ids, colors, class_images = result

                            figures[name] = figure

                            # Combine class IDs from C and C2
                            for class_id in class_ids:
                                if class_id not in class_legend_ids:
                                    class_legend_ids.append(class_id)

                            # Combine available class images
                            if class_images:
                                class_legend_images.update(class_images)

                        else:
                            figures[name] = result

                except Exception as e:
                    print(f"ERROR creating graph {name}: {e}")

            if not figures:
                print("No graphs available in JSON.")
                return

            class_legend_ids.sort(key=class_sort_key)

            # ============================================================
            # Shared class legend
            # ============================================================

            def create_class_legend(class_ids, colors, class_images):

                legend_items = []

                for class_id in class_ids:

                    color = colors[str(class_id)]
                    img_src = class_images.get(str(class_id))

                    # Image or placeholder
                    if img_src:
                        image = html.Img(
                            src=img_src,
                            style={
                                "width": "70px",
                                "height": "70px",
                                "borderRadius": "50%",
                                "objectFit": "cover",
                                "flexShrink": "0",
                                "border": f"2px solid {color}"
                            }
                        )
                    else:
                        image = html.Div(
                            "",
                            style={
                                "width": "40px",
                                "height": "40px",
                                "borderRadius": "50%",
                                "backgroundColor": "#eeeeee",
                                "border": "1px solid #cccccc",
                                "flexShrink": "0"
                            }
                        )

                    image_button = html.Button(
                        image,
                        id={
                            "type": "class-image",
                            "index": str(class_id)
                        },
                        n_clicks=0,
                        title=f"Show Class {class_id}",
                        style={
                            "background": "none",
                            "border": "none",
                            "padding": "0",
                            "cursor": "pointer"
                        }
                    )

                    legend_items.append(
                        html.Div(
                            [
                                image_button,
                                html.Div(
                                    style={
                                        "width": "18px",
                                        "height": "4px",
                                        "backgroundColor": color,
                                        "flexShrink": "0"
                                    }
                                ),
                                html.Span(
                                    f"Class {class_id}",
                                    style={"fontSize": "13px"}
                                )
                            ],
                            style={
                                "display": "flex",
                                "alignItems": "center",
                                "gap": "7px",
                                "padding": "5px 10px"
                            }
                        )
                    )

                return html.Div(
                    legend_items,
                    style={
                        "display": "flex",
                        "flexWrap": "wrap",
                        "justifyContent": "center",
                        "alignItems": "center",
                        "gap": "8px",
                        "padding": "10px"
                    }
                )

            # ============================================================
            # Dash application
            # ============================================================

            app = Dash(__name__)
            app.title = "Scipion - Particle analysis"

            # ============================================================
            # Header with logos
            # ============================================================

            header_children = []

            smartscope_icon = Path(__file__).parent / "../icon.png"

            scipion_icon = (
                Path(__file__).parent / "../objects/scipion_logo_normal.png"
            )

            logo_children = []

            if smartscope_icon.exists():

                logo_children.append(
                    html.Img(
                        src=(
                            "data:image/png;base64,"
                            + base64.b64encode(
                                smartscope_icon.read_bytes()
                            ).decode()
                        ),
                        style={"height": "50px"}
                    )
                )

            if scipion_icon.exists():

                logo_children.append(
                    html.Img(
                        src=(
                            "data:image/png;base64,"
                            + base64.b64encode(
                                scipion_icon.read_bytes()
                            ).decode()
                        ),
                        style={"height": "50px"}
                    )
                )

            header_children.append(
                html.Div(
                    logo_children,
                    style={
                        "display": "flex",
                        "alignItems": "center",
                        "gap": "15px"
                    }
                )
            )

            project_info = [
                html.Div(f"Scipion project:  {self._project.getShortName()}")
            ]

            if session_details:
                project_info.extend(
                    html.Div(line)
                    for line in session_details.split("\n")
                )

            header_children.append(
                html.Div(
                    project_info,
                    style={"fontSize": "14px"}
                )
            )

            header = html.Div(
                header_children,
                style={
                    "display": "flex",
                    "flexDirection": "row",
                    "alignItems": "center",
                    "gap": "30px",
                    "padding": "15px",
                    "width": "100%",
                    "boxSizing": "border-box"
                }
            )

            # ============================================================
            # Graph layout
            # ============================================================

            # First row: A1, A2 and A3
            top_graphs = []

            for name in ("A1", "A2", "A3"):

                if name in figures:

                    top_graphs.append(
                        dcc.Graph(
                            id=f"graph-{name}",
                            figure=figures[name],
                            config={"responsive": True},
                            style={
                                "width": "100%",
                                "minWidth": "0"
                            }
                        )
                    )

            # Second row: one shared legend + C + C2
            bottom_graphs = []

            if "C" in figures and class_legend_ids:
                bottom_graphs.append(
                    html.Div(
                        html.Button(
                            "View all 2D-class areas",
                            id="all-classes",
                            n_clicks=0,
                            style={
                                "padding": "8px 16px",
                                "cursor": "pointer",
                                "border": "1px solid #cccccc",
                                "borderRadius": "5px",
                                "backgroundColor": "#f5f5f5"
                            }
                        ),
                        style={
                            "display": "flex",
                            "justifyContent": "center",
                            "padding": "10px"
                        }
                    )
                )

            if class_legend_ids:
                bottom_graphs.append(
                    create_class_legend(
                        class_legend_ids,
                        class_colors,
                        class_legend_images
                    )
                )

            for graph_name in ("C", "C2"):

                if graph_name in figures:

                    bottom_graphs.append(
                        dcc.Graph(
                            id=f"graph-{graph_name}",
                            figure=figures[graph_name],
                            config={"responsive": True},
                            style={"width": "100%"}
                        )
                    )

            app.layout = html.Div(
                [
                    header,

                    # First row: A1, A2 and A3
                    html.Div(
                        top_graphs,
                        style={
                            "display": "grid",
                            "gridTemplateColumns": (
                                f"repeat({len(top_graphs)}, minmax(0, 1fr))"
                            ) if top_graphs else "none",
                            "gap": "15px",
                            "width": "100%",
                            "alignItems": "start"
                        }
                    ),

                    # Second row: shared legend, C and C2
                    html.Div(
                        bottom_graphs,
                        style={
                            "width": "100%",
                            "marginTop": "20px"
                        }
                    )
                ],
                style={
                    "display": "flex",
                    "flexDirection": "column",
                    "alignItems": "center",
                    "width": "100%",
                    "padding": "10px",
                    "boxSizing": "border-box"
                }
            )

            # ============================================================
            # Interactive class selection
            # ============================================================

            if "C" in figures and "C2" in figures and class_legend_ids:

                @app.callback(
                    [
                        Output("graph-C", "figure"),
                        Output("graph-C2", "figure")
                    ],
                    [
                        Input(
                            {"type": "class-image", "index": ALL},
                            "n_clicks"
                        ),
                        Input("all-classes", "n_clicks")
                    ]
                )
                def update_class_graph(class_clicks, all_clicks):

                    triggered = callback_context.triggered

                    if not triggered or triggered[0]["prop_id"] == ".":
                        return figures["C"], figures["C2"]

                    prop_id = triggered[0]["prop_id"]
                    component_id = prop_id.rsplit(".", 1)[0]

                    # Restore all classes
                    if component_id == "all-classes":
                        return create_C()[0], create_C2()[0]

                    # Selected class image
                    try:
                        triggered_id = json.loads(component_id)
                        selected_class = triggered_id["index"]

                    except (ValueError, KeyError, TypeError):
                        return figures["C"], figures["C2"]

                    result_C = create_C(selected_class)
                    result_C2 = create_C2(selected_class)

                    return (
                        result_C[0] if result_C else figures["C"],
                        result_C2[0] if result_C2 else figures["C2"]
                    )
            # ============================================================
            # Launch Dash server
            # ============================================================


            def find_free_port(start_port=8050, max_attempts=ATTEMPTS_FREE_PORT):
                for port in range(start_port, start_port + max_attempts):
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        try:
                            s.bind(("127.0.0.1", port))
                            return port
                        except OSError:
                            continue

                raise RuntimeError(
                    f"Cannot start Dash: all {max_attempts} ports "
                    f"({start_port}-{start_port + max_attempts - 1}) are occupied.\n\n"
                    "To identify the processes using these ports, run:\n"
                    f"  lsof -i :{start_port}-{start_port + max_attempts - 1}\n\n"
                    "To stop a specific process, run:\n"
                    "  kill <PID>\n\n"
                    "If the process does not stop, you can force it with:\n"
                    "  kill -9 <PID>"
                )

            port = find_free_port(start_port=8050, max_attempts=5)

            def open_browser():
                webbrowser.open(f"http://127.0.0.1:{port}/")

            def run_dash():
                app.run_server(
                    debug=False,
                    host="127.0.0.1",
                    port=port,
                    use_reloader=False
                )

            threading.Thread(target=run_dash, daemon=True).start()
            threading.Timer(1, open_browser).start()

            print(f"Server Dash running: http://127.0.0.1:{port}/")

    def _getClassImages(self):
        class_images = {}

        self.classImagesDict = {}

        if self.protocol.goodClassesOrigin.get() == 0:
            goodClasses2d = self.protocol.goodClasses2DRelion.get()
        else:
            totalC = self.protocol.totalClasses2D.get()
            goodClasses2d = SetOfClasses2D.create(outputPath=self._getPath(), prefix='_goodC')
            goodClasses2d.copyInfo(totalC)
            listGood = []
            for c in self.protocol.goodClasses2DCryoasses.get().iterItems():
                listGood.append(c.getIndex())
            enableFunc = lambda cls: cls.getObjId() in listGood
            goodClasses2d.appendFromClasses(totalC, filterClassFunc=enableFunc)

        for c in goodClasses2d:
            representative = c.getRepresentative()

            path_mrc = representative.getFileName()
            classNumber = representative.getIndex()

            self.classImagesDict[classNumber] = f"{classNumber}@{path_mrc}"

        class_images_dict = getattr(self, 'classImagesDict', {})

        for class_id, img_ref in class_images_dict.items():
            if not img_ref:
                print("WARNING: Empty image reference")
                continue

            try:
                idx, path_mrc = img_ref.split('@')
                idx = int(idx)

                with mrcfile.open(path_mrc) as mrc:
                    idx = idx % mrc.data.shape[0]
                    img_data = mrc.data[idx - 1].copy()

                img_norm = 255 * (
                        (img_data - img_data.min()) /
                        (img_data.ptp() + 1e-6)
                )

                img_norm = img_norm.astype(np.uint8)

                img_pil = PILImage.fromarray(img_norm)

                # # Save PNG to disk
                # png_path = os.path.join(
                #     debug_dir, f"class_{class_id}.png"
                # )
                #
                # img_pil.save(png_path)

                # Encode to Base64
                buffer = io.BytesIO()
                img_pil.save(buffer, format="PNG")

                encoded = base64.b64encode(
                    buffer.getvalue()
                ).decode("utf-8")

                class_images[str(class_id)] = (
                    f"data:image/png;base64,{encoded}"
                )

            except Exception as e:
                print(f"ERROR class {class_id}: {e}")
                import traceback
                traceback.print_exc()

        return class_images

'''

def plotlySetup(json_path):
    # ============================================================
    # Load JSON data
    # ============================================================

    with open(json_path, "r") as f:
        data = json.load(f)

    bin_labels = data["bin_labels"]
    n_bins = len(bin_labels)

    # Extract interval boundaries
    bin_edges = []

    for label in bin_labels:
        start, end = label.split("-")
        bin_edges.append((float(start), float(end)))

    # Numeric center of each bin
    bin_centers = [(start + end) / 2 for start, end in bin_edges]

    # All boundaries for X axis
    x_ticks = [bin_edges[0][0]] + [end for start, end in bin_edges]

    # ============================================================
    # Common configuration
    # ============================================================

    title_font = dict(
        size=18,
        color="darkblue",
        family="Arial, sans-serif"
    )

    common_layout = dict(
        template="plotly_white",
        font=dict(family="Arial, sans-serif", size=12),
        margin=dict(l=55, r=25, t=75, b=90),
        bargap=0.15,
        hovermode="x unified",
        autosize=True,
    )

    def validate_data(values, name):
        """Check that the number of values matches bin_labels."""

        if values is None:
            return False

        if len(values) != n_bins:
            print(
                f"WARNING: {name} has {len(values)} values, "
                f"but bin_labels has {n_bins}."
            )
            return False

        return True

    def create_figure(title, y_title, height=400):

        fig = go.Figure()

        fig.update_layout(
            title=dict(
                text=title,
                font=title_font,
                x=0.5
            ),
            height=height,
            **common_layout
        )

        fig.update_xaxes(
            title="Mean Hole Intensity",
            tickmode="array",
            tickvals=x_ticks,
            ticktext=[str(int(x)) for x in x_ticks],
            range=[x_ticks[0], x_ticks[-1]]
        )

        fig.update_yaxes(title=y_title)

        return fig

    # ============================================================
    # Shared class colors for C and C2
    # ============================================================

    class_palette = [
        "#4E79A7",  # Blue
        "#F28E2B",  # Orange
        "#59A14F",  # Green
        "#E15759",  # Red
        "#B07AA1",  # Purple
        "#76B7B2",  # Teal
        "#EDC948",  # Yellow
        "#FF9DA7",  # Pink
        "#9C755F",  # Brown
        "#BAB0AC",  # Gray

        "#2F4B7C",  # Dark blue
        "#A05195",  # Dark purple
        "#D45087",  # Magenta
        "#665191",  # Violet
        "#00876C",  # Dark green
        "#7A9E9F",  # Blue gray
        "#C17C3A",  # Ochre
        "#6B8E23",  # Olive
        "#8C564B",  # Brick brown
        "#7F7FBC"  # Periwinkle
    ]

    def class_sort_key(class_id):
        return (
            int(class_id) if str(class_id).isdigit() else float("inf"),
            str(class_id)
        )

    # Get all class IDs from both graphs
    section_C = data.get("C_GoodPartPercentClass", {})

    class_data_C = section_C.get("class_share_per_bin_percentages")

    if not class_data_C:
        class_data_C = section_C.get("class_good_percentages", {})

    class_data_C2 = section_C.get("class_good_count", {})

    all_class_ids = sorted(
        set(class_data_C.keys()) | set(class_data_C2.keys()),
        key=class_sort_key
    )

    # One color per class, shared by C and C2
    class_colors = {
        str(class_id): class_palette[i % len(class_palette)]
        for i, class_id in enumerate(all_class_ids)
    }

    # ============================================================
    # A1 - Micrographs pass
    # ============================================================

    def create_A1():

        section = data.get("A1_micPass")

        if not section:
            return None

        percentages = section.get("percentPass")
        acquired = section.get("acquired_counts")
        passed = section.get("pass_counts")
        labels = section.get("bar_labels")

        if not validate_data(percentages, "A1.percentPass"):
            return None

        customdata = None

        if (
            validate_data(acquired, "A1.acquired_counts")
            and validate_data(passed, "A1.pass_counts")
        ):
            customdata = np.column_stack((passed, acquired))

        fig = create_figure(
            "A1 - Micrographs pass",
            "Micrographs pass (%)"
        )

        fig.add_trace(go.Bar(
            x=bin_centers,
            y=percentages,
            name="Percent micrographs pass the filter",
            marker=dict(color="#7d498a"),
            text=[
                label if value != 0 else ""
                for label, value in zip(labels, percentages)
            ] if validate_data(labels, "A1.bar_labels") else None,
            textposition="outside",
            customdata=customdata,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Pass: %{y:.2f}%<br>"
                "Passed / acquired: %{customdata[0]} / "
                "%{customdata[1]}"
                "<extra></extra>"
            ) if customdata is not None else
            "<b>%{x}</b><br>Pass: %{y:.2f}%<extra></extra>"
        ))

        fig.update_yaxes(range=[0, 110])

        return fig

    # ============================================================
    # A2 - Particle count
    # ============================================================

    def create_A2():

        section = data.get("A2_partCount")

        if not section:
            return None

        means = section.get("particle_means")
        stds = section.get("particle_stds")

        if not validate_data(means, "A2.particle_means"):
            return None

        stds_valid = validate_data(stds, "A2.particle_stds")

        error_y = None

        if stds_valid:
            error_y = dict(
                type="data",
                array=stds,
                visible=True,
                thickness=1.5,
                width=4
            )

        fig = create_figure(
            "A2 - Mean particles per micrograph",
            "Mean number of particles"
        )

        fig.add_trace(go.Bar(
            x=bin_centers,
            y=means,
            name="Mean particles",
            marker=dict(
                color="#7d498a",
                pattern_shape=".",
                pattern_fgcolor="rgb(196, 230, 200)",
                pattern_size=7
            ),
            error_y=error_y,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Mean: %{y:.2f}<extra></extra>"
            )
        ))

        # Calculate the maximum including error bars
        means_array = np.asarray(means, dtype=float)

        if stds_valid:
            stds_array = np.asarray(stds, dtype=float)
        else:
            stds_array = np.zeros(len(means_array))

        upper_values = means_array + stds_array
        finite_values = upper_values[np.isfinite(upper_values)]

        y_max = float(np.max(finite_values)) if len(finite_values) else 1.0

        if y_max <= 0:
            y_max = 1.0

        fig.update_yaxes(
            range=[0, y_max * 1.1],
            autorange=False
        )

        return fig

    # ============================================================
    # A3 - Good particle percentage
    # ============================================================

    def create_A3():

        section = data.get("A3_GoodPartPercent")

        if not section:
            return None

        percentages = section.get("good_percentages")
        good = section.get("good_counts")
        bad = section.get("bad_counts")
        total = section.get("total_counts")
        labels = section.get("bar_labels")

        if not validate_data(percentages, "A3.good_percentages"):
            return None

        customdata = None

        if (
            validate_data(good, "A3.good_counts")
            and validate_data(bad, "A3.bad_counts")
            and validate_data(total, "A3.total_counts")
        ):
            customdata = np.column_stack((good, bad, total))

        fig = create_figure(
            "A3 - Good particles percentage",
            "Good particles (%)"
        )

        fig.add_trace(go.Bar(
            x=bin_centers,
            y=percentages,
            name="Good particles",
            marker=dict(color="rgba(0,150,0,0.65)"),
            text=[
                label if value != 0 else ""
                for label, value in zip(labels, percentages)
            ] if validate_data(labels, "A3.bar_labels") else None,
            textposition="outside",
            customdata=customdata,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Good particles: %{y:.2f}%<br>"
                "Good: %{customdata[0]}<br>"
                "Bad: %{customdata[1]}<br>"
                "Total: %{customdata[2]}"
                "<extra></extra>"
            ) if customdata is not None else
            "<b>%{x}</b><br>Good: %{y:.2f}%<extra></extra>"
        ))

        fig.update_yaxes(range=[0, 110])

        return fig

    # ============================================================
    # C - Good particle percentage by 2D class
    # ============================================================

    def create_C():

        class_images = {}

        section = data.get("C_GoodPartPercentClass")

        if not section:
            return None

        class_data = section.get("class_share_per_bin_percentages")

        y_title = "Good particles per class (%)"
        chart_title = "C - Good particles distribution by 2D class"

        if not class_data:
            class_data = section.get("class_good_percentages")

            y_title = "Percentage within each class (%)"
            chart_title = (
                "C - Good particles distribution across bins by 2D class"
            )

        if not class_data:
            return None

        fig = create_figure(
            chart_title,
            y_title,
            height=550
        )

        class_ids = sorted(class_data.keys(), key=class_sort_key)

        valid_class_ids = []

        for class_id in class_ids:

            values = class_data[class_id]

            if not validate_data(values, f"C.class_{class_id}"):
                continue

            color = class_colors[str(class_id)]
            valid_class_ids.append(class_id)

            fig.add_trace(go.Scatter(
                x=bin_centers,
                y=values,
                name=f"Class {class_id}",
                mode="lines",
                stackgroup="one",
                showlegend=False,
                opacity=0.85,
                line=dict(
                    width=0.5,
                    color=color,
                    shape="spline"
                ),
                fillcolor=color,
                hovertemplate=(
                    f"<b>Class {class_id}</b><br>"
                    "Bin: %{x}<br>"
                    "Percentage: %{y:.2f}%"
                    "<extra></extra>"
                )
            ))

        fig.update_layout(
            hovermode="x unified",
            showlegend=False
        )

        if section.get("class_share_per_bin_percentages"):
            fig.update_yaxes(range=[0, 100])

        return fig, valid_class_ids, class_colors, class_images

    # ============================================================
    # C2 - Absolute number of good particles by 2D class
    # ============================================================

    def create_C2():

        section = data.get("C_GoodPartPercentClass", {})
        class_data = section.get("class_good_count", {})

        if not class_data:
            return None

        fig = create_figure(
            "C2 - Total good particles by 2D class",
            "Number of good particles",
            height=550
        )

        class_ids = sorted(
            class_data.keys(),
            key=class_sort_key
        )

        valid_class_ids = []

        for class_id in class_ids:

            values = class_data[class_id]

            if not validate_data(values, f"C2.class_good_count[{class_id}]"):
                continue

            color = class_colors[str(class_id)]
            valid_class_ids.append(class_id)

            fig.add_trace(go.Scatter(
                x=bin_centers,
                y=values,
                mode="lines",
                name=f"Class {class_id}",
                stackgroup="one",
                line=dict(
                    color=color,
                    width=1,
                    shape="spline"
                ),
                fillcolor=color,
                showlegend=False,
                hovertemplate=(
                    f"<b>Class {class_id}</b><br>"
                    "Bin: %{x}<br>"
                    "Particles: %{y:,.0f}"
                    "<extra></extra>"
                )
            ))

        fig.update_layout(
            hovermode="x unified",
            showlegend=False
        )

        fig.update_yaxes(rangemode="tozero")

        return fig, valid_class_ids, class_colors, {}

    # ============================================================
    # Create available figures
    # ============================================================

    graph_creators = [
        ("A1", create_A1),
        ("A2", create_A2),
        ("A3", create_A3),
        ("C", create_C),
        ("C2", create_C2)
    ]

    figures = {}

    # Shared legend information
    class_legend_ids = []
    class_legend_images = {}

    for name, creator in graph_creators:

        try:
            result = creator()

            if result is not None:

                if name in ("C", "C2"):

                    figure, class_ids, colors, class_images = result

                    figures[name] = figure

                    # Combine class IDs from C and C2
                    for class_id in class_ids:
                        if class_id not in class_legend_ids:
                            class_legend_ids.append(class_id)

                    # Combine available class images
                    if class_images:
                        class_legend_images.update(class_images)

                else:
                    figures[name] = result

        except Exception as e:
            print(f"ERROR creating graph {name}: {e}")

    if not figures:
        print("No graphs available in JSON.")
        return

    class_legend_ids.sort(key=class_sort_key)

    # ============================================================
    # Shared class legend
    # ============================================================

    def create_class_legend(class_ids, colors, class_images):

        legend_items = []

        for class_id in class_ids:

            color = colors[str(class_id)]
            img_src = class_images.get(str(class_id))

            # Image or placeholder
            if img_src:

                image = html.Img(
                    src=img_src,
                    style={
                        "width": "40px",
                        "height": "40px",
                        "borderRadius": "50%",
                        "objectFit": "cover",
                        "flexShrink": "0"
                    }
                )

            else:

                image = html.Div(
                    "",
                    style={
                        "width": "40px",
                        "height": "40px",
                        "borderRadius": "50%",
                        "backgroundColor": "#eeeeee",
                        "border": "1px solid #cccccc",
                        "flexShrink": "0"
                    }
                )

            legend_items.append(
                html.Div(
                    [
                        image,

                        html.Div(
                            style={
                                "width": "18px",
                                "height": "4px",
                                "backgroundColor": color,
                                "flexShrink": "0"
                            }
                        ),

                        html.Span(
                            f"Class {class_id}",
                            style={"fontSize": "13px"}
                        )
                    ],
                    style={
                        "display": "flex",
                        "alignItems": "center",
                        "gap": "7px",
                        "padding": "5px 10px"
                    }
                )
            )

        return html.Div(
            legend_items,
            style={
                "display": "flex",
                "flexWrap": "wrap",
                "justifyContent": "center",
                "alignItems": "center",
                "gap": "8px",
                "padding": "10px"
            }
        )

    # ============================================================
    # Dash application
    # ============================================================

    app = Dash(__name__)
    app.title = "Scipion - Particle analysis"

    # ============================================================
    # Header with logos
    # ============================================================

    header_children = []

    smartscope_icon = Path(__file__).parent / "../icon.png"

    scipion_icon = (
        Path(__file__).parent / "../objects/scipion_logo_normal.png"
    )

    logo_children = []

    if smartscope_icon.exists():

        logo_children.append(
            html.Img(
                src=(
                    "data:image/png;base64,"
                    + base64.b64encode(
                        smartscope_icon.read_bytes()
                    ).decode()
                ),
                style={"height": "50px"}
            )
        )

    if scipion_icon.exists():

        logo_children.append(
            html.Img(
                src=(
                    "data:image/png;base64,"
                    + base64.b64encode(
                        scipion_icon.read_bytes()
                    ).decode()
                ),
                style={"height": "50px"}
            )
        )

    header_children.append(
        html.Div(
            logo_children,
            style={
                "display": "flex",
                "alignItems": "center",
                "gap": "15px"
            }
        )
    )

    project_info = [
        html.Div("Scipion project: PROJECTNAME")
    ]

    session_details = "sessionDetails"

    if session_details:
        project_info.extend(
            html.Div(line)
            for line in session_details.split("\n")
        )

    header_children.append(
        html.Div(
            project_info,
            style={"fontSize": "14px"}
        )
    )

    header = html.Div(
        header_children,
        style={
            "display": "flex",
            "flexDirection": "row",
            "alignItems": "center",
            "gap": "30px",
            "padding": "15px",
            "width": "100%",
            "boxSizing": "border-box"
        }
    )

    # ============================================================
    # Graph layout
    # ============================================================

    # First row: A1, A2 and A3
    top_graphs = []

    for name in ("A1", "A2", "A3"):

        if name in figures:

            top_graphs.append(
                dcc.Graph(
                    id=f"graph-{name}",
                    figure=figures[name],
                    config={"responsive": True},
                    style={
                        "width": "100%",
                        "minWidth": "0"
                    }
                )
            )

    # Second row: one shared legend + C + C2
    bottom_graphs = []

    if class_legend_ids:

        bottom_graphs.append(
            create_class_legend(
                class_legend_ids,
                class_colors,
                class_legend_images
            )
        )

    for graph_name in ("C", "C2"):

        if graph_name in figures:

            bottom_graphs.append(
                dcc.Graph(
                    id=f"graph-{graph_name}",
                    figure=figures[graph_name],
                    config={"responsive": True},
                    style={"width": "100%"}
                )
            )

    app.layout = html.Div(
        [
            header,

            # First row: A1, A2 and A3
            html.Div(
                top_graphs,
                style={
                    "display": "grid",
                    "gridTemplateColumns": (
                        f"repeat({len(top_graphs)}, minmax(0, 1fr))"
                    ) if top_graphs else "none",
                    "gap": "15px",
                    "width": "100%",
                    "alignItems": "start"
                }
            ),

            # Second row: shared legend, C and C2
            html.Div(
                bottom_graphs,
                style={
                    "width": "100%",
                    "marginTop": "20px"
                }
            )
        ],
        style={
            "display": "flex",
            "flexDirection": "column",
            "alignItems": "center",
            "width": "100%",
            "padding": "10px",
            "boxSizing": "border-box"
        }
    )

    # ============================================================
    # Launch Dash server
    # ============================================================

    def open_browser():
        webbrowser.open("http://127.0.0.1:8050/")

    print("Starting Dash server...")

    threading.Timer(1, open_browser).start()

    app.run(
        debug=False,
        host="127.0.0.1",
        port=8050,
        use_reloader=False
    )

if __name__ == "__main__":

    json_path = "/home/agarcia/Downloads/ChatG_noMic.json"

    plotlySetup(json_path)
    


'''