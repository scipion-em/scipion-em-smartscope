# **************************************************************************
# *
# * Authors: Alberto Garcia Mena   (alberto.garcia@cnb.csic.es)# *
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

"""
This protocol connect with smartscope in streaming. Recives all information
from the API, collect it in Scipion objects and will be able to communicate
to Smartscope to take decission about the acquisition
"""
from pyworkflow.utils import Message
from pyworkflow import BETA, UPDATED, NEW, PROD
from pwem.protocols.protocol_import.base import ProtImport
from pwem.protocols import ProtBoxSizeCheckpoint
from pyworkflow.protocol import ProtStreamingBase, getUpdatedProtocol
from pwem.objects import SetOfClasses2D, SetOfAverages, Class2D, SetOfMicrographs
from . import smartscopeConnection
import pyworkflow.utils as pwutils
from smartscope import Plugin
from pyworkflow.object import Set
from ..objects.data import Hole
from heapq import nlargest
from pyworkflow.protocol import params, STEPS_PARALLEL
from ..objects.dataCollection import *
import time
from ..constants import *
from collections import defaultdict
import numpy as np
import shutil
import glob


class smartscopeFeedback(ProtImport, ProtStreamingBase):
    """
    This protocol will provide a weight distribution for the intensity ranges (ice tickness ranges)
    based on the processing pipeline. If only is provided the micrographs filtered, it will provide a weight distribution
    based on the percent of good holes (holes with micrographs whis pass the threshold - mainly resolution threshold)
    If the 2D class distribution and good class distribution is provided, it will provide a weight distribution based on
    the percent of good particles of each range of intensity and for each good class, will be inversely proportional to the
    population of each class. If both sets are provided the weight will be calculated taking in to acount both statistics.
    """
    _label = 'Feedback'
    _devStatus = BETA
    _possibleOutputs = {'SetOfSquares': SetOfSquares,
                        'SetOfHoles': SetOfHoles,
                        'SetOfHolesRejected': SetOfHoles,
                         'SetOfHolesPassFilter': SetOfHoles}
    percentBins = ['0','10','20', '30', '40', '50', '60', '70', '80', '90']

    def __init__(self, **args):
        ProtImport.__init__(self, **args)
        #self.stepsExecutionMode = STEPS_PARALLEL

        self.token = Plugin.getVar(SMARTSCOPE_TOKEN)
        self.endpoint = Plugin.getVar(SMARTSCOPE_LOCALHOST)
        self.dataPath = Plugin.getVar(SMARTSCOPE_DATA_SESSION_PATH)

        self.pyClient = MainPyClient(self.token, self.endpoint)
        self.connectionClient = dataCollection(self.pyClient)

    def _defineParams(self, form):
        # --------------------------- INPUT section ---------------------------
        form.addSection(label=Message.LABEL_INPUT)
        form.addParam('inputProtocol', params.PointerParam,
                      pointerClass='EMProtocol', label="Input Smartscope connection", important=True,
                      help="Smartscope connection protocol")

        form.addParam('micrographs', params.PointerParam,
                       pointerClass='SetOfMicrographs',
                       label="Micrographs",
                       help='Micrographs')

        groupMic = form.addGroup('Micrographs filter')
        groupMic.addParam('MicrographsFilter', params.BooleanParam, default=True,
                      label="Enable micrographs feedback",
                      help='Allow to calculate feedback based on a set of micrographs that pass an specific threshold as resolution threshold')

        form.addParam('particles_2DClass', params.EnumParam, default=0,
                      choices=['None', 'ParticlesFilter', 'Classes2DFilter'],
                      display=params.EnumParam.DISPLAY_HLIST,
                      label='Enable particles or 2DClasses feedback',
                      help='Enable particles or 2DClasses based on the availability on the workflow. If there is 2D Classes the statistics will be enrich')
        

        # --------------------------- Filter feedback section -----------------
        groupMic.addParam('micsPassFilter', params.PointerParam, pointerClass='SetOfMicrographs',
                      important=True, allowsNull=False,
                      condition='MicrographsFilter',
                      label='Filtered micrographs',
                      help='Select a set of micrographs filtered by any protocol.')
        groupMic.addParam('triggerMicrograph', params.IntParam, default=200,
                      expertLevel=params.LEVEL_ADVANCED,
                      condition='MicrographsFilter',
                      label="Micrographs to launch the protocol",
                      help='Number of micrographs that pass the filters to launch the statistics. Default 200')
        groupMic.addParam('emptyBinsPercent', params.EnumParam,
                      choices=self.percentBins, default=2, display=params.EnumParam.DISPLAY_COMBO,
                      expertLevel=params.LEVEL_ADVANCED,
                      condition='MicrographsFilter',
                      label="Percent empty bins in the histogram",
                      help="In the histogram of number of holes acquired (with movies), this parameter represent the"
                            " percent of empty bins allowed to feedback Smartscope (20% by default). Higher less restrictive")

        # ---------------------------Particles feedback section ---------------------
        groupPart = form.addGroup('Particles', condition='particles_2DClass==1 or particles_2DClass==2')
        groupPart.addParam('inputParticles', params.PointerParam,
                      condition='particles_2DClass==1 or particles_2DClass==2',
                      label="Input particles",
                      important=True, pointerClass='SetOfParticles',
                      help='Select the input particles (images)')

        groupPart.addParam('triggerParticles', params.IntParam, default=5000,
                      expertLevel=params.LEVEL_ADVANCED,
                      condition='particles_2DClass==1',
                      label="Particles to launch the evaluations",
                      help='Number of particles to evaluate the statistics. Default 5000 particles')

        # --------------------------- 2D feedback section ---------------------
        groupClass = form.addGroup('2D Classes', condition='particles_2DClass==2')

        groupClass.addParam('totalClasses2D', params.PointerParam, allowsNull=False,
                      condition='particles_2DClass==2',
                      pointerClass='SetOfClasses2D',
                      important=True,
                      label="Classes2D",
                      help='Set of Classes2D calculated by a classifier')
        groupClass.addParam('goodClassesOrigin', params.EnumParam, default=0,
                      condition='particles_2DClass==2',
                      choices=['setOfClasses2D (Xmipp, Relion and Cryoasses)', 'setOfAverages (Cryoasses)'],
                      display=params.EnumParam.DISPLAY_HLIST,
                      label='Select the protocol that generate the good2Dclasses ranked',
                      help='Xmipp and Relion generates setOf2DClasses and Cryoasses SetOfAverages or setOf2DClasses depend on the orign, select the protocol the good classes come from.')
        groupClass.addParam('goodClasses2DRelion', params.PointerParam,
                       condition='goodClassesOrigin==0 and particles_2DClass==2',
                       pointerClass='SetOfClasses2D',
                       label="Good Classes2D from Relion",
                       help='Set of good Classes2D calculated by Relion ranker')
        groupClass.addParam('goodClasses2DCryoasses', params.PointerParam,
                       condition='goodClassesOrigin==1 and particles_2DClass==2',
                       pointerClass='SetOfAverages',
                       label="Good Classes2D from Cryoasses",
                       help='Set of good Classes2D calculated by Cryoasses ranker')
        groupClass.addParam('percentGoodPartcilesHole', params.EnumParam,
                      condition='particles_2DClass==2',
                      expertLevel=params.LEVEL_ADVANCED,
                      choices=self.percentBins, default=5, display=params.EnumParam.DISPLAY_COMBO,
                      label="Percent good particles to consider good Hole",
                      help="Percent of good particles in a Hole to consider that the hole is a good Hole or a Hole to consider. Default 50%")

        # --------------------------- Simulator section -----------------------
        groupMic.addParam('simulator', params.BooleanParam, default=False,
                      expertLevel=params.LEVEL_ADVANCED,
                      condition='MicrographsFilter',
                      label="Enable to simulate the screening",
                      help='If True the number of movies available will be the ones related to the micrographs. If False the number of movies will be the number reported by SmartscopeConnection')
        groupMic.addParam('micsAll', params.PointerParam, pointerClass='SetOfMicrographs',
                      condition='simulator',
                      expertLevel=params.LEVEL_ADVANCED, allowsNull=True,
                      label='Micrographs Simulated',
                      help='Select a set of micrographs from any protocol if you are simulating')
        # --------------------------- Streaming section -----------------------
        form.addSection('Streaming')
        form.addParam('refreshTime', params.IntParam, default=240,
                      label="Time to refresh protocol",
                      help="Time to refresh data collected (minimum 240 secs) and update the feedback if neccesary")

    def getInputProtocol(self):
        prot = self.inputProtocol.get()
        prot.setProject(self.getProject())
        if isinstance(prot, smartscopeConnection):
            return prot
        else:
            return False

    def updateProtocolInputs(self):
        updatedProt = getUpdatedProtocol(self.getInputProtocol())
        if hasattr(updatedProt, 'Grids'):
            self.grids = updatedProt.Grids
        if hasattr(updatedProt, 'Holes'):
            self.holes = updatedProt.Holes
        if hasattr(updatedProt, 'Squares'):
            self.squares = updatedProt.Squares
        if hasattr(updatedProt, 'MoviesSS'):
            self.movies = updatedProt.MoviesSS
        if hasattr(updatedProt, 'Session'):
            self.sessionId = updatedProt.Session

    def _initialize(self):
        # DEBUGALBERTO START
        import os
        fname = "/home/agarcia/Documents/attachActionDebug.txt"
        if os.path.exists(fname):
            os.remove(fname)
        fjj = open(fname, "a+")
        fjj.write('ALBERTO--------->onDebugMode PID {}'.format(os.getpid()))
        fjj.close()
        print('ALBERTO--------->onDebugMode PID {}'.format(os.getpid()))
        import time
        time.sleep(5)
        # DEBUGALBERTO END
        # Streaming state (from feedback filter)
        self.intensityRangeSet = False
        self.initialNumMics = 0
        self.finish = False
        self.zeroTime = time.time()
        self.rTime = self.refreshTime.get()
        # if self.rTime < 240: #TODO uncomment it
        #     self.rTime = 240
        self.launchFirstIteration = False
        self.micsNoProcesed = 0
        self.stopIteration = False
        self.launchIteration = False
        self.nBins = 10

        # Input sets
        self.ParticlesFilter = self.particles_2DClass == 1
        self.Classes2DFilter = self.particles_2DClass == 2
        self.fMics = self.micsPassFilter.get()
        self.Particles = self.inputParticles.get()
        self.MicrographsF = self.MicrographsFilter.get()

        self.totalMicssByGrid = defaultdict(list) #TODO it does not consider the multishot, the hole does not know about how many shots it will have
        self.acquiredMicssByGrid = defaultdict(list)
        self.passMicsByGrid = defaultdict(list)
        self.rejectedMicssByGrid = defaultdict(list)
        self.particlesClassIntensityByGrid = {}
        self.coordsSquares = defaultdict(dict)
        self.labelSquares = defaultdict(dict)
        self.meanPartPerHoleSquares = defaultdict(dict)
        self.micPassPercentSquares = defaultdict(dict)
        self.goodPartPercentSquares = defaultdict(dict)
        self.goodPartPercentPerClassSquares = defaultdict(lambda: defaultdict(dict))



        # Load Smartscope outputs and session info
        self.updateProtocolInputs()
        updatedProt = getUpdatedProtocol(self.getInputProtocol())
        self.saveInExtraFile(SMARTSCOPE_URL_SESION_FILE, open(os.path.join(updatedProt._getExtraPath(), SMARTSCOPE_URL_SESION_FILE)).read())
        self.saveInExtraFile('sessionDetails.txt', open(os.path.join(updatedProt._getExtraPath(), 'summary.txt')).read())
        src_dir = updatedProt._getExtraPath()
        dst_dir = self._getExtraPath()
        pattern = os.path.join(src_dir, f'{ATLAS_PNG}*.png')
        print(f'Patttttttttttttttttttttttern: {pattern}')
        copied = []
        for src_path in glob.glob(pattern):
            if os.path.isfile(src_path):
                shutil.copy2(src_path, dst_dir)
                copied.append(src_path)



        if self.MicrographsF and (self.ParticlesFilter or self.Classes2DFilter):
            self.SOH = SetOfHoles.create(outputPath=self._getPath(), suffix='All')
            self.outputsToDefine = {'SetOfSquares': SetOfSquares.create(outputPath=self._getPath(), suffix=''),
                                'SetOfBestHoles': SetOfHoles.create(outputPath=self._getPath(), suffix='Best'),
                                'SetOfHolesPass': SetOfHoles.create(outputPath=self._getPath(), prefix='Pass'),
                                'SetOfHolesRejected': SetOfHoles.create(outputPath=self._getPath(), prefix='Rejected')}
        elif self.MicrographsF and not (self.ParticlesFilter or self.Classes2DFilter):
            self.outputsToDefine = {'SetOfSquares': SetOfSquares.create(outputPath=self._getPath(), suffix=''),
                                    'SetOfHolesPass': SetOfHoles.create(outputPath=self._getPath(), prefix='Pass'),
                                    'SetOfHolesRejected': SetOfHoles.create(outputPath=self._getPath(), prefix='Rejected')}
        else: #Just particles or 2DClasses
            self.outputsToDefine = {'SetOfSquares': SetOfSquares.create(outputPath=self._getPath(), suffix=''),
                                    'SetOfBestHoles':SetOfHoles.create(outputPath=self._getPath(), suffix='Best')}
        self._defineOutputs(**self.outputsToDefine)

        # protocol parameters steps
        self.info(f'MicrographsF: {self.MicrographsF}\n'
                  f'ParticlesFilter: {self.ParticlesFilter}\n'
                  f'Classes2DFilter: {self.Classes2DFilter}\n')

    def saveInExtraFile(self, fileName, text):
        fileP = self._getExtraPath(fileName)
        with open(fileP, "w") as f:
            f.write(text)

    def checkFinish(self):
        # Evaluate if the protocol has to finish after the next iteration
        if self.MicrographsF and not self.ParticlesFilter and not self.Classes2DFilter:
            return not self.fMics.isStreamOpen()
        elif self.MicrographsF and self.ParticlesFilter and not self.Classes2DFilter:
            return self.fMics.isStreamOpen() and self.Particles.isStreamOpen()
        elif self.MicrographsF and not self.ParticlesFilter and self.Classes2DFilter:
            return not self.fMics.isStreamOpen()  # TODO relion and cryoasses class ranker not implemented on streaming
        elif not self.MicrographsF and self.ParticlesFilter:
            return not self.Particles.isStreamOpen()
        elif not self.MicrographsF and self.Classes2DFilter:
            return True # TODO relion and cryoasses class ranker not implemented on streaming

    def checkStartIteration(self):
        # Evaluate if the steps has to be launched based on time or elements criteria
        def evaluateMicsNum():
            if len(self.fMics.getFiles()) >= self.triggerMicrograph.get():
                self.info(f'Input micrographs {len(self.fMics.getFiles())} >= trigger micrographs set {self.triggerMicrograph.get()}')
                return True
            return False

        def evaluatePartNum():
            if len(self.Particles) >= self.triggerParticles.get():
                self.info(f'Input particles {len(self.Particles)} >= trigger particles set {self.triggerParticles.get()}')
                return True
            return False

        if self.MicrographsF and self.ParticlesFilter:
            return evaluateMicsNum() and evaluatePartNum()

        elif self.MicrographsF and not self.ParticlesFilter:
            return evaluateMicsNum()

        elif not self.MicrographsF and self.ParticlesFilter:
            return evaluatePartNum()

        elif not self.MicrographsF and not self.ParticlesFilter:
            return True

    # --------------------------- STEPS ---------------------------------------
    def stepsGeneratorStep(self):
        """
        This step should be implemented by any streaming protocol.
        It should check its input and when ready conditions are met
        call the self._insertFunctionStep method.
        """
        self.startIterationTime = time.time()
        self._initialize()

        def isEnabled(value):
            return bool(value.get()) if hasattr(value, 'get') else bool(value)

        while True:
            if  self.checkStartIteration():
                while self.stopIteration == False:
                    if time.time() - self.startIterationTime >= self.rTime:
                        self.startIterationTime = time.time()
                        self.fMics = self.micsPassFilter.get()
                        self.Particles = self.inputParticles.get()
                        self.MicrographsF = self.MicrographsFilter.get()
                        self.micrographsEnabled = isEnabled(self.MicrographsF)
                        self.particlesEnabled = isEnabled(self.ParticlesFilter)
                        self.classesEnabled = isEnabled(self.Classes2DFilter)
                        self.stopIteration = self.checkFinish()

                        t0 = time.perf_counter()
                        if self.Classes2DFilter:
                            self.collect2DClasses()
                            t01 = time.perf_counter()
                            self.info("[TIME]: collect2DClasses: %.3f s" % (t01 - t0))
                        t1 = time.perf_counter()

                        self.collectHolesAndSquares()
                        t2 = time.perf_counter()
                        self.info("[TIME]: collect Holes and Squares: %.3f s" % (t2 - t1))

                        if self.MicrographsF:
                            t10 = time.perf_counter()
                            self.micsStatistics()
                            t11 = time.perf_counter()
                            self.info("[TIME]: micsStatistics: %.3f s" % (t11 - t10))
                        if self.ParticlesFilter or self.Classes2DFilter:
                            t10 = time.perf_counter()
                            self.particlesStatistisc()
                            t11 = time.perf_counter()
                            self.info("[TIME]: particlesStatistisc: %.3f s" % (t11 - t10))
                        if self.Classes2DFilter:
                            t10 = time.perf_counter()
                            self.class2DStatistics()
                            t11 = time.perf_counter()
                            self.info("[TIME]: class2DStatistics: %.3f s" % (t11 - t10))
                        tsq0 = time.perf_counter()
                        self.squareStatistics()
                        tsq1 = time.perf_counter()
                        self.info("[TIME]: squareStatistics: %.3f s" % (tsq1 - tsq0))
                        t3 = time.perf_counter()
                        self.writeStatistics()
                        t4 = time.perf_counter()
                        self.info("[TIME]: writeStatistics: %.3f s" % (t4 - t3))
                        self.dataPreparation()
                        t5 = time.perf_counter()
                        self.info("[TIME]: dataPreparation: %.3f s" % (t5 - t4))
                        self.createOutputs()
                        t6 = time.perf_counter()
                        self.info("[TIME]: createOutputs: %.3f s" % (t6 - t5))
                        tFinal = time.perf_counter()
                        self.info("[TIME]: Total time: %.3f s" % (tFinal - t0))
                    else:
                        self.info(f'Waitting next iteration. Refreshing time: {self.rTime}')
                        time.sleep(self.rTime / 2)

                self.info('Finished iterations')
                return
            self.info('Iterations has no started')
            time.sleep(30)

    def collectHolesAndSquares(self):
        sessionshots = self.collectSessionShots()
        self.holePixelSize = None
        self.dictHoles = {}
        self.dictSquares = {}
        self.dictMovies = {}
        self.dictPassHoles = {}
        self.dictRejectHoles = {}

        # HOLE COLLECTION----------
        for hole in self.holes:
            H_ID = hole.getHoleId()
            holeC = hole.clone()
            intensity = hole.getSelectorValue()
            try:
                if self.movies.getItem("_hole_id", H_ID):
                    self.dictHoles[H_ID] = {'Hole': holeC, 'GridID': hole.getGridId(), 'Shots': sessionshots, 'Acquired': 0, 'Pass': 0, 'Rejected': 0, 'particles': 0, 'goodParticles': 0, 'badParticles': 0, 'intensity': intensity, 'ClassDistribution': {}}
            except UnboundLocalError:
                self.dictHoles[H_ID] = {'Hole': holeC, 'GridID': hole.getGridId(), 'Shots': sessionshots, 'Acquired': 0, 'Pass': 0, 'Rejected': 0, 'particles': 0, 'goodParticles': 0, 'badParticles': 0, 'intensity': intensity, 'ClassDistribution': {}}

            if not self.holePixelSize and hole.getPixelSize():
                self.holePixelSize = hole.getPixelSize()

        # SQUARE COLLECTION----------
        for square in self.squares:
            SQ_ID = square.getSquareId()
            squareC = square.clone()
            coordX = square.getX_png()
            coordY = square.getY_png()
            clasiffy = square.getClassifierLabel()
            number = square.getNumber()
            try:
                if self.movies.getItem("_square_id", SQ_ID):
                    self.dictSquares[SQ_ID] = {'Square': squareC, 'number': number, 'GridID': square.getGridId(), 'Shots': sessionshots,
                                               'Acquired': 0, 'Pass': 0, 'Rejected': 0, 'particles': 0, 'goodParticles': 0,
                                               'badParticles': 0, 'intensity': None, 'coordX': coordX, 'coordY': coordY,
                                               'clasiffy': clasiffy, 'ClassDistribution': {}, 'holesAcquired': 0}
            except UnboundLocalError:
                self.dictSquares[SQ_ID] = {'Square': squareC, 'number': number, 'GridID': square.getGridId(), 'Shots': sessionshots,
                                           'Acquired': 0, 'Pass': 0, 'Rejected': 0, 'particles': 0, 'goodParticles': 0,
                                           'badParticles': 0, 'intensity': None, 'coordX': coordX, 'coordY': coordY,
                                           'clasiffy': clasiffy, 'ClassDistribution': {}, 'holesAcquired': 0}

        listHolesAcquired = []
        for m in self.movies:
            self.dictMovies[m.getMicName()] = m.clone()
            self.dictHoles[m.getHoleId()]['Acquired'] += 1
            self.dictHoles[m.getHoleId()]['Rejected'] += 1
            self.dictSquares[m.getSquareId()]['Acquired'] += 1
            self.dictSquares[m.getSquareId()]['Rejected'] += 1
            if m.getHoleId() not in listHolesAcquired:
                listHolesAcquired.append(m.getHoleId())
                self.dictSquares[m.getSquareId()]['holesAcquired'] += 1

            # MICROGRAPHS COLLECTION----------
        if self.MicrographsF:
            self.info('Micrographs information hole collection')

            for mic in self.fMics:
                H_ID = self.dictMovies[mic.getMicName()].getHoleId()
                SQ_ID = self.dictMovies[mic.getMicName()].getSquareId()
                self.dictHoles[H_ID]['Pass'] += 1
                self.dictHoles[H_ID]['Rejected'] -= 1
                self.dictSquares[SQ_ID]['Pass'] += 1
                self.dictSquares[SQ_ID]['Rejected'] -= 1

            for hole_id, hole in self.dictHoles.items():
                if hole['Pass'] >= hole['Rejected']:
                    self.dictPassHoles[hole_id] = hole['Hole'].clone()
                else:
                    self.dictRejectHoles[hole_id] = hole['Hole'].clone()

        # 2DCLASSES COLLECTION----------
        if self.Classes2DFilter:
            self.info('2DClasses information hole collection')

            self.info(f'Total classe: {len(self.totalC)} Good Classe: {len(self.goodC)}')
            self.holePixelSize = None
            self.moviePixelSize = None
            self.movieShapeX = None
            self.movieShapeY = None

            totalClassParticlesNum = sum(c.getSize() for c in self.totalC.iterItems())
            totalParticlesNum = len(self.inputParticles.get())
            goodParticlesNum = sum(c.getSize() for c in self.goodC.iterItems())
            self.info(f'Total particles: {totalParticlesNum}\n'
                      f'Total class particles: {totalClassParticlesNum}\n'
                      f'Good Class particles: {goodParticlesNum}\n'
                      f'Bad Class particles: {totalClassParticlesNum - goodParticlesNum}'
                      f'Bad particles: {totalParticlesNum - goodParticlesNum}')

            movie_cache = {}
            self.info('\nCollecting particles ...')
            self.goodClasses = set(c.getObjId() for c in self.goodC.iterItems(orderBy='id', direction='ASC'))
            self.particlesCoords = {'Good': {}, 'Bad': {}}
            self.dictClassParticles = {}

            for c in self.goodC.iterItems(orderBy='id', direction='ASC'):
                self.dictClassParticles[c.getObjId()] = c

            good_ids = {p.getObjId() for p in self.goodC.iterItems()}
            next_mark = 25
            for i, particleTotal in enumerate(self.inputParticles.get(), 1):#TODO recorro todas las particulas!
                #for p in self.totalC.iterClassItems():  # iterRows
                mic_name = particleTotal.getCoordinate().getMicName()
                if mic_name in movie_cache:
                    movie = movie_cache[mic_name]
                else:
                    movie = self.movies.getItem("_micName", mic_name)
                    movie_cache[mic_name] = movie
                if not self.moviePixelSize and movie.getSamplingRate():
                    self.moviePixelSize = movie.getSamplingRate()
                if not self.movieShapeX and movie.getDimensions():
                    self.movieShapeX = movie.getDimensions()[0]
                    self.movieShapeY = movie.getDimensions()[1]

                H_ID = movie.getHoleId()
                SQ_ID = movie.getSquareId()

                if particleTotal.getObjId() in good_ids:
                    partClassID = particleTotal.getClassId()
                    # self.debug(f"micName: {p.getCoordinate().getMicName()} | H_ID: {H_ID}")
                    self.dictHoles[H_ID]['goodParticles'] += 1
                    self.dictHoles[H_ID]['particles'] += 1
                    self.dictSquares[SQ_ID]['goodParticles'] += 1
                    self.dictSquares[SQ_ID]['particles'] += 1

                    if self.dictHoles[H_ID]['ClassDistribution'].get(partClassID):
                        self.dictHoles[H_ID]['ClassDistribution'][partClassID] += 1
                    else:
                        self.dictHoles[H_ID]['ClassDistribution'][partClassID] = 1

                    if self.dictSquares[SQ_ID]['ClassDistribution'].get(partClassID):
                        self.dictSquares[SQ_ID]['ClassDistribution'][partClassID] += 1
                    else:
                        self.dictSquares[SQ_ID]['ClassDistribution'][partClassID] = 1
                    # self.debug('H_ID: {}  resolution: {}'.format(H_ID, p.getCTF().getResolution()))
                else:
                    self.dictHoles[H_ID]['badParticles'] += 1
                    self.dictHoles[H_ID]['particles'] += 1
                    self.dictSquares[SQ_ID]['badParticles'] += 1
                    self.dictSquares[SQ_ID]['particles'] += 1
                    # self.debug('hole: {} \t- movie: {}'.format(H_ID, os.path.basename(movie.getMicName())))

                progress = int(i * 100 / totalParticlesNum)

                if progress >= next_mark:
                    self.info(f'Particles processed: {next_mark}% ({i}/{totalParticlesNum})')
                    next_mark += 25


        # PARTICLES COLLECTION----------
        elif self.ParticlesFilter:
            self.info('Particles information hole collection')
            movie_cache = {}
            for p in self.inputParticles.get():
                mic_name = p.getCoordinate().getMicName()
                if mic_name in movie_cache:
                    movie = movie_cache[mic_name]
                else:
                    movie = self.movies.getItem("_micName", mic_name)
                    movie_cache[mic_name] = movie
                H_ID = movie.getHoleId()
                SQ_ID = movie.getSquareId()
                self.dictHoles[H_ID]['particles'] += 1
                self.dictSquares[SQ_ID]['particles'] += 1


    def collect2DClasses(self):
        if self.totalClasses2D.get() is not None:
            self.totalC = self.totalClasses2D.get()
            if self.goodClassesOrigin.get() == 0:
                self.goodC = self.goodClasses2DRelion.get()
            else:
                self.goodC = SetOfClasses2D.create(outputPath=self._getPath(), prefix='_goodC')
                self.goodC.copyInfo(self.totalC)
                listGood = [c.getIndex() for c in self.goodClasses2DCryoasses.get().iterItems()]
                enableFunc = lambda cls: cls.getObjId() in listGood
                self.goodC.appendFromClasses(self.totalC, filterClassFunc=enableFunc)

            self.badC = []
            for t in self.totalC:
                flag = any(t.getObjId() == g.getObjId() for g in self.goodC)
                if not flag:
                    self.badC.append(t)

    def collectSessionShots(self):
        #Assign number of shots for the holes not acquired
        #We assume that all holes in the same session have the same shots per hole
        for hole in self.holes:
            shots = hole.getShots()
            if shots != 0:
                return shots


    # --------------------------- STATISTICS ------------------------------------
    def micsStatistics(self):
        '''This function create list of holes based on the behaves of a grids'''
        self.info('\nmicsStatistics ...')
        self.gridIDList = []
        for holeID, hole_data in self.dictHoles.items():
            h = hole_data['Hole']
            shots = hole_data['Shots']
            acqs = hole_data['Acquired']
            passF = hole_data['Pass']
            reject = hole_data['Rejected']
            intensity = hole_data['intensity']
            if intensity == None or intensity == '':
                self.error(f'hole without intensity: {holeID}')
            grid_id = h.getGridId()
            if not grid_id in self.gridIDList: self.gridIDList.append(grid_id)
            for s in range(shots):
                self.totalMicssByGrid[grid_id].append(intensity)
            if acqs != 0:
                for a in range(acqs):
                    self.acquiredMicssByGrid[grid_id].append(intensity)
            if passF != 0:
                for a in range(passF):
                    self.passMicsByGrid[grid_id].append(intensity)
            if reject != 0:
                for a in range(reject):
                    self.rejectedMicssByGrid[grid_id].append(intensity)

    def particlesStatistisc(self):
        self.gridIDList = []

        self.particlesByIntensityByGrid = defaultdict(list)
        self.goodBadParticlesByIntensityByGrid = defaultdict(list)

        for holeID, hole_data in self.dictHoles.items():
            h = hole_data['Hole']
            gridID = h.getGridId()
            if not gridID in self.gridIDList: self.gridIDList.append(gridID)
            intensity = hole_data['intensity']
            holeParticles = hole_data['particles']
            if intensity == None or intensity == '':
                self.error(f'hole without intensity: {holeID}')
            elif self.micrographsEnabled and (hole_data['Acquired'] == 0 or hole_data['Pass'] == 0):
                pass
            elif holeParticles > 0:
                self.particlesByIntensityByGrid[gridID].append({'intensity': int(round(intensity, 1)), 'particles': holeParticles})
                if self.Classes2DFilter:
                    self.goodBadParticlesByIntensityByGrid[gridID].append(
                        {'intensity': int(round(intensity, 1)),
                         'particles': holeParticles,
                         'goodParticles': hole_data['goodParticles'],
                         'badParticles': hole_data['badParticles']})

    def class2DStatistics(self):
        for holeID, hole_data in self.dictHoles.items():
            for classID, goodParticles in hole_data['ClassDistribution'].items():
                self.particlesClassIntensityByGrid.setdefault(classID, []).append({
                    'HoleID': holeID,
                    'intensity': int(round(hole_data['intensity'], 1)),
                    'goodParticles': goodParticles,
                })

        self.nBins = self.sturgesBinsCalc(len(self.dictHoles))


    def squareStatistics(self):
        for key, value in self.dictSquares.items():
            grid_id = value['Square'].getGridId()
            squareNumber = value['number']
            self.coordsSquares[grid_id][squareNumber] = (value['coordX'], value['coordY'])
            self.labelSquares[grid_id][squareNumber] = value['clasiffy']
            if self.MicrographsF:
                self.micPassPercentSquares[grid_id][squareNumber] = value['Pass'] / value['Acquired']
            if self.ParticlesFilter or self.Classes2DFilter:
                self.meanPartPerHoleSquares[grid_id][squareNumber] = int(value['particles'] / value['holesAcquired']) if value['holesAcquired'] else 0
            if self.Classes2DFilter:
                self.goodPartPercentSquares[grid_id][squareNumber] = value['goodParticles'] / value['particles'] if value['particles'] else 0
                for classID, goodParticles in value['ClassDistribution'].items():
                    self.goodPartPercentPerClassSquares[grid_id][classID][squareNumber] = goodParticles

    def writeStatistics(self):
        """Export statistics for the WebBrowser viewer."""
        self.dataStatistics = {}
        self.dataStatisticSquare = {}
        for grid in self.gridIDList:
            self.dataStatistics[grid] = {}
            self.dataStatisticSquare[grid] = {}

            def toInt(value):
                try:
                    value = float(value)
                    return int(round(value)) if np.isfinite(value) else None
                except (TypeError, ValueError):
                    return None

            # Common histogram bins, independent of the statistics filters.
            intensities = [
                value
                for holeData in self.dictHoles.values()
                if (value := toInt(holeData['intensity'])) is not None
            ]

            if intensities:
                intensities = self.IQR(intensities)
                binEdges = np.histogram_bin_edges(intensities, bins=self.nBins)
                binCenters = ((binEdges[:-1] + binEdges[1:]) / 2).tolist()
                binEdges = binEdges.tolist()
            else:
                binEdges = []
                binCenters = []

            self.dataStatistics[grid] = {
                'nBins': self.nBins,
                'binEdges': binEdges,
                'binCenters': binCenters
            }

            # Micrograph statistics
            if self.micrographsEnabled:
                self.nBins = self.sturgesBinsCalc(len(self.totalMicssByGrid[grid]))

                def intensitiesByGrid(dataByGrid):
                    return {
                        str(gridID): [
                            value
                            for v in values
                            if (value := toInt(v)) is not None
                        ]
                        for gridID, values in dataByGrid.items()
                    }

                self.dataStatistics[grid]['micrographsByIntensity'] = {
                    'total': intensitiesByGrid(self.totalMicssByGrid),
                    'acquired': intensitiesByGrid(self.acquiredMicssByGrid),
                    'pass': intensitiesByGrid(self.passMicsByGrid),
                    'rejected': intensitiesByGrid(self.rejectedMicssByGrid)
                }

            # Particle statistics
            if self.particlesEnabled or self.classesEnabled:
                particlesByGrid = {}
                if not self.micrographsEnabled:
                    self.nBins = self.sturgesBinsCalc(len(self.dictHoles))  # TODO; dictHoles should take into a count the grids

                for gridID, rows in self.particlesByIntensityByGrid.items():
                    particlesByGrid[str(gridID)] = [
                        {
                            'intensity': toInt(row['intensity']),
                            'particles': int(row['particles'])
                        }
                        for row in rows
                        if toInt(row['intensity']) is not None
                    ]

                self.dataStatistics[grid]['particlesByIntensityByGrid'] = particlesByGrid

            # 2D class statistics
            if self.classesEnabled:
                for gridID, rows in self.goodBadParticlesByIntensityByGrid.items():
                    goodBadParticles = {}
                    goodBadParticles[str(gridID)] = [
                        {
                            'intensity': toInt(row['intensity']),
                            'particles': int(row['particles']),
                            'goodParticles': int(row['goodParticles']),
                            'badParticles': int(row['badParticles'])
                        }
                        for row in rows
                        if toInt(row['intensity']) is not None
                    ]

                self.dataStatistics[grid]['goodBadParticlesByIntensityByGrid'] = goodBadParticles

                gridByHole = {
                    holeID: str(holeData['Hole'].getGridId())
                    for holeID, holeData in self.dictHoles.items()
                }

                particlesByClass = {}

                for classID, rows in self.particlesClassIntensityByGrid.items():
                    particlesByClass[str(classID)] = [
                        {
                            'holeID': str(row['HoleID']),
                            'gridID': gridByHole.get(row['HoleID']),
                            'intensity': toInt(row['intensity']),
                            'goodParticles': int(row['goodParticles'])
                        }
                        for row in rows
                        if toInt(row['intensity']) is not None
                    ]

                self.dataStatistics[grid]['particlesClassIntensityByGrid'] = particlesByClass

            # os.makedirs(os.path.dirname(outputPath), exist_ok=True)
            #
            # with open(outputPath, 'w', encoding='utf-8') as f:
            #     json.dump(self.dataStatistics[grid], f, indent=2, allow_nan=False)

        # --------------------------- CREATE OUTPUTS functions ----------------------

    def dataPreparation(self):
        '''Parse the dataStatistics variable to achive a set of numpy arrays on for each plot'''
        self.dictListToPlot= {}

        for grid in self.gridIDList:
            data = self.dataStatistics[grid]
            bin_edges = np.array(data["binEdges"], dtype=float)
            n_bins = len(bin_edges) - 1
            bin_labels = [
                f"{bin_edges[i]:.0f} - {bin_edges[i + 1]:.0f}"
                for i in range(n_bins)
            ]

            self.dictListToPlot['bin_labels'] = bin_labels

            # ---------------------------------------------------
            # Plot-A1: percent mics pass filter for each bin range
            if self.micrographsEnabled:
                acquired_dict = data["micrographsByIntensity"]["acquired"]
                pass_dict = data["micrographsByIntensity"]["pass"]

                acquired_values = np.concatenate([np.array(v, dtype=float) for v in acquired_dict.values()])
                pass_values = np.concatenate([np.array(v, dtype=float) for v in pass_dict.values()])

                acquired_counts, _ = np.histogram(acquired_values, bins=bin_edges)
                pass_counts, _ = np.histogram(pass_values, bins=bin_edges)

                pass_percentages = np.where(
                    acquired_counts > 0,
                    np.round((pass_counts / acquired_counts) * 100, 2),
                    0.0
                ).tolist()

                bar_labels = [
                    f"{pct:.1f}%<br>({p}/{a})"
                    for pct, p, a in zip(pass_percentages, pass_counts, acquired_counts)
                ]

                acquired_counts = acquired_counts.tolist()
                pass_counts = pass_counts.tolist()
                percentPass = [
                    round((passed / acquired * 100),2) if acquired > 0 else 0
                    for passed, acquired in zip(pass_counts, acquired_counts)
                ]
                self.dictListToPlot['A1_micPass'] = {'bar_labels': bar_labels,
                                                     'acquired_counts': acquired_counts,
                                                     'pass_counts': pass_counts,
                                                     'percentPass': percentPass}

            # ---------------------------------------------------
            # Plot-A2: mean number of particles for each bin range for micrographs with >0 particles
            if self.particlesEnabled or self.classesEnabled:
                particles_by_grid = data.get("particlesByIntensityByGrid", {})
                all_entries = [item for entries in particles_by_grid.values() for item in entries]

                particle_sums = np.zeros(n_bins, dtype=float)
                entry_counts = np.zeros(n_bins, dtype=int)
                particle_sq_sums = np.zeros(n_bins, dtype=float)

                if all_entries:
                    non_zero_entries = [e for e in all_entries if e["particles"] > 0]
                    if non_zero_entries:
                        intensities = np.array([e["intensity"] for e in non_zero_entries], dtype=float)
                        particles = np.array([e["particles"] for e in non_zero_entries], dtype=float)

                        counts_h, _ = np.histogram(intensities, bins=bin_edges)
                        sums_h, _ = np.histogram(intensities, bins=bin_edges, weights=particles)
                        sq_sums_h, _ = np.histogram(intensities, bins=bin_edges, weights=particles ** 2)

                        entry_counts += counts_h
                        particle_sums += sums_h
                        particle_sq_sums += sq_sums_h

                means_arr = np.where(entry_counts > 0, particle_sums / entry_counts, 0.0)
                stds_arr = np.where(
                    entry_counts > 0,
                    np.sqrt(np.maximum(0.0, (particle_sq_sums / entry_counts) - (means_arr ** 2))),
                    0.0
                )
                particle_means = np.round(means_arr, 0).tolist()
                particle_stds = np.round(stds_arr, 0).tolist()

                self.dictListToPlot['A2_partCount'] = {'particle_means': particle_means,
                                                       'particle_stds': particle_stds}

            # ---------------------------------------------------
            # Plot-A3: percent of good particles for each bin range
            if self.classesEnabled:
                good_sums = np.zeros(n_bins, dtype=float)
                bad_sums = np.zeros(n_bins, dtype=float)
                gb_by_grid = data.get("goodBadParticlesByIntensityByGrid", {})

                if isinstance(gb_by_grid, dict):
                    all_entries = [item for entries in gb_by_grid.values() for item in entries]
                else:
                    all_entries = gb_by_grid

                if all_entries:
                    intensities = np.array([e["intensity"] for e in all_entries], dtype=float)
                    good_particles = np.array([e["goodParticles"] for e in all_entries], dtype=float)
                    bad_particles = np.array([e["badParticles"] for e in all_entries], dtype=float)

                    good_h, _ = np.histogram(intensities, bins=bin_edges, weights=good_particles)
                    bad_h, _ = np.histogram(intensities, bins=bin_edges, weights=bad_particles)

                    good_sums += good_h
                    bad_sums += bad_h

                total_particles = good_sums + bad_sums

                good_percentages = np.where(
                    total_particles > 0,
                    np.round((good_sums / total_particles) * 100, 2),
                    0.0
                ).tolist()

                good_counts = good_sums.astype(int).tolist()
                bad_counts = bad_sums.astype(int).tolist()
                total_counts = total_particles.astype(int).tolist()


                bar_labels = [
                    f"{pct:.1f}%<br>({g}/{t})"
                    for pct, g, t in zip(good_percentages, good_counts, total_counts)
                ]

                self.dictListToPlot['A3_GoodPartPercent'] = {'bar_labels': bar_labels,
                                                             'good_counts':good_counts,
                                                             'bad_counts':bad_counts,
                                                             'total_counts': total_counts,
                                                             'good_percentages': good_percentages}

            # ---------------------------------------------------
            # Plot-C: percent good particles for each bin range for each 2DClass
            if self.classesEnabled:
                class_good_sums = {}
                classes_dict = data.get("particlesClassIntensityByGrid", data)

                for class_id, entries in classes_dict.items():
                    if not isinstance(entries, list):
                        continue

                    if class_id not in class_good_sums:
                        class_good_sums[class_id] = np.zeros(n_bins, dtype=float)

                    if entries:
                        intensities = np.array([e["intensity"] for e in entries], dtype=float)
                        good_particles = np.array([e["goodParticles"] for e in entries], dtype=float)

                        good_h, _ = np.histogram(intensities, bins=bin_edges, weights=good_particles)
                        class_good_sums[class_id] += good_h

                # Sort the classes (numerically if they are digits such as ?6,? ?7,? ?8,? ?9?)
                class_names = sorted(
                    class_good_sums.keys(),
                    key=lambda k: (int(k) if str(k).isdigit() else float("inf"), str(k))
                )

                # 1. A list containing the total number of valid particles in each class (in the same order as `class_names`)
                total_particles_per_class = [
                    int(class_good_sums[cls].sum())
                    for cls in class_names
                ]

                # Total global de partículas buenas por bin (sumando todas las clases)
                total_good_per_bin = sum(class_good_sums.values()) if class_good_sums else np.zeros(n_bins)

                # 2. Percent good particles per bin range for each 2Dclass
                # - `class_good_percentages`: respecto al total de partículas buenas de esa propia clase (suma 100% a lo largo de los bins)
                # - `class_share_per_bin_percentages`: proporción de esa clase frente al total de partículas buenas en cada bin
                class_good_percentages = {}
                class_share_per_bin_percentages = {}
                class_good_count = {}
                for cls in class_names:
                    counts = class_good_sums[cls]
                    total_cls = counts.sum()
                    class_good_count[cls] = counts.astype(int).tolist()
                    pct_cls = np.zeros_like(counts, dtype=float)
                    np.divide(counts * 100.0, total_cls, out=pct_cls, where=total_cls > 0)
                    class_good_percentages[cls] = np.round(pct_cls, 2).tolist()

                    pct_bin = np.zeros_like(counts, dtype=float)
                    np.divide(counts * 100.0, total_good_per_bin, out=pct_bin, where=total_good_per_bin > 0)
                    class_share_per_bin_percentages[cls] = np.round(pct_bin, 2).tolist()

                self.dictListToPlot['C_GoodPartPercentClass'] = {'total_particles_per_class': total_particles_per_class,
                                                                 'total_good_per_bin': total_good_per_bin,
                                                                 'class_good_count': class_good_count,
                                                                 'class_good_percentages':class_good_percentages,
                                                                 'class_share_per_bin_percentages': class_share_per_bin_percentages}

            output_path = os.path.join(self._getExtraPath(), f'{TO_PLOT_JSON}{grid}.json')

            def _json_default(obj):
                if isinstance(obj, np.ndarray):
                    return obj.tolist()
                if isinstance(obj, np.integer):
                    return int(obj)
                if isinstance(obj, np.floating):
                    return float(obj)
                raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(self.dictListToPlot, f, indent=4, ensure_ascii=False, default=_json_default)


            # ---------------------------------------------------
            # Plot-D: Square spatial distribution

            squares_data = {}

            for squareNumber, coords in self.coordsSquares[grid].items():

                square_data = {
                    'x': coords[0],
                    'y': coords[1],
                    'label': self.labelSquares[grid][squareNumber]
                }

                if self.micrographsEnabled:
                    square_data['micPassPercent'] = self.micPassPercentSquares[grid][squareNumber]

                if self.particlesEnabled or self.classesEnabled:
                    square_data['meanPartPerHole'] = self.meanPartPerHoleSquares[grid][squareNumber]

                if self.classesEnabled:
                    square_data['goodPartPercent'] = self.goodPartPercentSquares[grid][squareNumber]

                    square_data['classDistribution'] = {
                        classID: classData[squareNumber]
                        for classID, classData in self.goodPartPercentPerClassSquares[grid].items()
                        if squareNumber in classData
                    }

                squares_data[str(squareNumber)] = square_data

            squares_json = {'squares': squares_data}

            output_path = os.path.join(
                self._getExtraPath(), f'{TO_PLOT_SQUARE_JSON}{grid}.json'
            )

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(squares_json, f, indent=4, ensure_ascii=False)


    # --------------------------- UTILS ------------------------------------
    def sturgesBinsCalc(self, numElementes):
        import math
        return int(round(1 + math.log2(numElementes)))

    def IQR(self, intensityList):
        q1 = np.percentile(intensityList, 25)
        q3 = np.percentile(intensityList, 75)

        iqr = q3 - q1

        lower = q1 - TUKEY_CRITERIA * iqr
        upper = q3 + TUKEY_CRITERIA * iqr

        filtered_data = [
            x for x in intensityList
            if lower <= x <= upper
        ]
        return filtered_data


    # --------------------------- OUTPUTS ------------------------------------


    def createOutputs(self):
        self.info('\nGenerating outputs ...')

        if self.dictSquares:
            for s in self.dictSquares.values():
                if self.Classes2DFilter:
                    good = int(s['goodParticles'])
                    bad = int(s['badParticles'])
                    total = good + bad
                    s['Square'].setGoodParticles(good)
                    s['Square'].setBadParticles(bad)
                    s['Square'].set2DClassRepresentatives(String(s['ClassDistribution']))
                    s['Square'].setTotalParticles(total)
                    s['Square'].setHolesAcquired(s['holesAcquired'])
                elif self.ParticlesFilter:
                    s['Square'].setTotalParticles(int(s['particles']))
                    s['Square'].setHolesAcquired(s['holesAcquired'])
                self.SetOfSquares.copyInfo(self.squares)
                square2Add_copy = Square()
                square2Add_copy.copy(s['Square'], copyId=False)
                self.SetOfSquares.append(square2Add_copy)
                if self.hasAttribute('SetOfSquares'):
                    self.SetOfSquares.write()
                    outputAttr = getattr(self, 'SetOfSquares')
                    outputAttr.copy(self.SetOfSquares, copyId=False)
                    self._store(outputAttr)

        if self.MicrographsF:
            self.info('Outputs from micrographFilters')
            if self.dictPassHoles:
                for h in self.dictPassHoles:
                    self.createOutputStepPassFilter(self.SetOfHolesPass,self.dictPassHoles[h])
            if self.dictRejectHoles:
                for h in self.dictRejectHoles:
                    self.createOutputStepRejected(self.SetOfHolesRejected,self.dictRejectHoles[h])

        if self.Classes2DFilter:
            self.SetOfBestHoles.copyInfo(self.holes)
            bestHoles = (nlargest(NUMBER_HOLES_TO_VIEW, self.dictHoles.items())
                         if NUMBER_HOLES_TO_VIEW > 0
                         else list(self.dictHoles.items()))
            for key, value in bestHoles:
                h = self.holes.getItem("_hole_id", key)
                good = int(value['goodParticles'])
                bad = int(value['badParticles'])
                total = good + bad
                h.setGoodParticles(good)
                h.setBadParticles(bad)
                h.setTotalParticles(total)
                h.set2DClassRepresentatives(String(value['ClassDistribution']))
                hole2Add_copy = Hole()
                hole2Add_copy.copy(h, copyId=False)
                self.SetOfBestHoles.append(hole2Add_copy)
            self.SetOfBestHoles.write()

        elif self.ParticlesFilter:
            self.SetOfBestHoles.copyInfo(self.holes)
            bestHoles = sorted(self.dictHoles.items(),
                               key=lambda item: int(item[1]['particles']), reverse=True)[:NUMBER_HOLES_TO_VIEW]
            for key, value in bestHoles:
                total = int(value['particles'])
                h = self.holes.getItem("_hole_id", key)
                h.setTotalParticles(total)
                hole2Add_copy = Hole()
                hole2Add_copy.copy(h, copyId=False)
                self.SetOfBestHoles.append(hole2Add_copy)

            self.SetOfBestHoles.write()

    def createOutputStepRejected(self, SOHR, hole):
        SOHR.copyInfo(self.holes)
        hole2Add_copy = Hole()
        hole2Add_copy.copy(hole, copyId=False)
        SOHR.append(hole2Add_copy)
        if self.hasAttribute('SetOfHolesRejected'):
            SOHR.write()
            outputAttr = getattr(self, 'SetOfHolesRejected')
            outputAttr.copy(SOHR, copyId=False)
            self._store(outputAttr)

    def createOutputStepPassFilter(self, SOHPF, hole):
        SOHPF.copyInfo(self.holes)
        hole2Add_copy = Hole()
        hole2Add_copy.copy(hole, copyId=False)
        SOHPF.append(hole2Add_copy)
        if self.hasAttribute('SetOfHolesPassFilter'):
            SOHPF.write()
            outputAttr = getattr(self, 'SetOfHolesPassFilter')
            outputAttr.copy(SOHPF, copyId=False)
            self._store(outputAttr)


    # --------------------------- VALIDATION functions --------------------------
    def checkSmartscopeConnection(self):
        response = self.pyClient.getDetailsFromParameter('users')
        return response

    def _validate(self):
        errors = []
        if Plugin.getVar(
        	    SMARTSCOPE_TOKEN) == 'Read Smartscope documentation to get the token...':
            errors.append('SMARTSCOPE_TOKEN has not been configured, '
                          'please visit https://github.com/scipion-em/scipion-em-smartscope#configuration \n')
        if Plugin.getVar(SMARTSCOPE_LOCALHOST) == None:
            errors.append(
        	    'SMARTSCOPE_LOCALHOST has not been configured, please visit https://github.com/scipion-em/scipion-em-smartscope#configuration \n')
        dataPath = Plugin.getVar(SMARTSCOPE_DATA_SESSION_PATH)
        if dataPath == 'Path assigned to the data in the Smartscope installation':
            errors.append(
        	    'SMARTSCOPE_DATA_SESSION_PATH has not been configured, '
        	    'please visit https://github.com/scipion-em/scipion-em-smartscope#configuration \n')
        if not os.path.isdir(dataPath):
            errors.append(
        	    f'SMARTSCOPE_DATA_SESSION_PATH: {dataPath} has wrong configuration, '
        	    'please visit https://github.com/scipion-em/scipion-em-smartscope#configuration \n')


        if self.getInputProtocol() == False:
            errors.append('Protocol imnported is not the SmartscopeConnection one')
        response = self.checkSmartscopeConnection()
        try:
            response[0]['username']
        except Exception as e:
            try:
                errors.append('Error Smartscope connection:\n{}'.format(
        		    response['detail']))
            except Exception:
                errors.append(
        		    'Error Smartscope connection. Maybe launch Smartscope container...\n\n{}'.format(
        			    response))


        return errors


