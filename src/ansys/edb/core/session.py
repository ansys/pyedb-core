# Copyright (C) 2022 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Session manager for gRPC."""

from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
from enum import Enum
import errno
import json
import os
from pathlib import Path
from platform import system
from shutil import which
import socket
from struct import pack
from struct import unpack
import subprocess  # nosec B404
from sys import modules

from ansys.api.edb.v1.arc_data_pb2_grpc import ArcDataServiceStub
from ansys.api.edb.v1.board_bend_def_pb2_grpc import BoardBendDefServiceStub
from ansys.api.edb.v1.bondwire_def_pb2_grpc import ApdBondwireDefServiceStub
from ansys.api.edb.v1.bondwire_def_pb2_grpc import BondwireDefServiceStub
from ansys.api.edb.v1.bondwire_def_pb2_grpc import Jedec4BondwireDefServiceStub
from ansys.api.edb.v1.bondwire_def_pb2_grpc import Jedec5BondwireDefServiceStub
from ansys.api.edb.v1.bondwire_pb2_grpc import BondwireServiceStub
from ansys.api.edb.v1.bundle_term_pb2_grpc import BundleTerminalServiceStub
from ansys.api.edb.v1.cell_instance_pb2_grpc import CellInstanceServiceStub
from ansys.api.edb.v1.cell_pb2_grpc import CellServiceStub
from ansys.api.edb.v1.circle_pb2_grpc import CircleServiceStub
from ansys.api.edb.v1.component_def_pb2_grpc import ComponentDefServiceStub
from ansys.api.edb.v1.component_group_pb2_grpc import ComponentGroupServiceStub
from ansys.api.edb.v1.component_model_pb2_grpc import ComponentModelServiceStub
from ansys.api.edb.v1.component_model_pb2_grpc import DynamicLinkComponentModelServiceStub
from ansys.api.edb.v1.component_model_pb2_grpc import NPortComponentModelServiceStub
from ansys.api.edb.v1.component_pin_pb2_grpc import ComponentPinServiceStub
from ansys.api.edb.v1.component_property_pb2_grpc import ComponentPropertyServiceStub
from ansys.api.edb.v1.connectable_pb2_grpc import ConnectableServiceStub
from ansys.api.edb.v1.database_pb2_grpc import DatabaseServiceStub
from ansys.api.edb.v1.dataset_def_pb2_grpc import DatasetDefServiceStub
from ansys.api.edb.v1.debye_model_pb2_grpc import DebyeModelServiceStub
from ansys.api.edb.v1.die_property_pb2_grpc import DiePropertyServiceStub
from ansys.api.edb.v1.dielectric_material_model_pb2_grpc import DielectricMaterialModelServiceStub
from ansys.api.edb.v1.differential_pair_pb2_grpc import DifferentialPairServiceStub
from ansys.api.edb.v1.djordjecvic_sarkar_model_pb2_grpc import DjordjecvicSarkarModelServiceStub
from ansys.api.edb.v1.edb_error_manager_pb2_grpc import EDBErrorManagerServiceStub
from ansys.api.edb.v1.edge_term_pb2_grpc import EdgeServiceStub
from ansys.api.edb.v1.edge_term_pb2_grpc import EdgeTerminalServiceStub
from ansys.api.edb.v1.extended_net_pb2_grpc import ExtendedNetServiceStub
from ansys.api.edb.v1.group_pb2_grpc import GroupServiceStub
from ansys.api.edb.v1.hfss_pi_simulation_settings_pb2_grpc import HFSSPIAdvancedSettingsServiceStub
from ansys.api.edb.v1.hfss_pi_simulation_settings_pb2_grpc import HFSSPIGeneralSettingsServiceStub
from ansys.api.edb.v1.hfss_pi_simulation_settings_pb2_grpc import HFSSPISolverSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_settings_pb2_grpc import DCRSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_settings_pb2_grpc import HFSSAdvancedMeshingSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_settings_pb2_grpc import HFSSAdvancedSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_settings_pb2_grpc import HFSSGeneralSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_settings_pb2_grpc import HFSSOptionsSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_settings_pb2_grpc import HFSSSolverSettingsServiceStub
from ansys.api.edb.v1.hfss_simulation_setup_pb2_grpc import HfssSimulationSetupServiceStub
from ansys.api.edb.v1.hierarchy_obj_pb2_grpc import HierarchyObjectServiceStub
from ansys.api.edb.v1.ic_component_property_pb2_grpc import ICComponentPropertyServiceStub
from ansys.api.edb.v1.inst_array_pb2_grpc import InstArrayServiceStub
from ansys.api.edb.v1.io_component_property_pb2_grpc import IOComponentPropertyServiceStub
from ansys.api.edb.v1.io_manager_pb2_grpc import IOManagerServiceStub
from ansys.api.edb.v1.layer_collection_pb2_grpc import LayerCollectionServiceStub
from ansys.api.edb.v1.layer_map_pb2_grpc import LayerMapServiceStub
from ansys.api.edb.v1.layer_pb2_grpc import LayerServiceStub
from ansys.api.edb.v1.layout_component_pb2_grpc import LayoutComponentServiceStub
from ansys.api.edb.v1.layout_instance_context_pb2_grpc import LayoutInstanceContextServiceStub
from ansys.api.edb.v1.layout_instance_pb2_grpc import LayoutInstanceServiceStub
from ansys.api.edb.v1.layout_obj_instance_2d_geometry_pb2_grpc import LayoutObjInstance2DGeometryServiceStub
from ansys.api.edb.v1.layout_obj_instance_3d_geometry_pb2_grpc import LayoutObjInstance3DGeometryServiceStub
from ansys.api.edb.v1.layout_obj_instance_geometry_pb2_grpc import LayoutObjInstanceGeometryServiceStub
from ansys.api.edb.v1.layout_obj_instance_pb2_grpc import LayoutObjInstanceServiceStub
from ansys.api.edb.v1.layout_obj_pb2_grpc import LayoutObjServiceStub
from ansys.api.edb.v1.layout_pb2_grpc import LayoutServiceStub
from ansys.api.edb.v1.material_def_pb2_grpc import MaterialDefServiceStub
from ansys.api.edb.v1.material_property_thermal_modifier_pb2_grpc import MaterialPropertyThermalModifierServiceStub
from ansys.api.edb.v1.mcad_model_pb2_grpc import McadModelServiceStub
from ansys.api.edb.v1.model_pb2_grpc import ModelServiceStub
from ansys.api.edb.v1.multipole_debye_model_pb2_grpc import MultipoleDebyeModelServiceStub
from ansys.api.edb.v1.net_class_pb2_grpc import NetClassServiceStub
from ansys.api.edb.v1.net_pb2_grpc import NetServiceStub
from ansys.api.edb.v1.netlist_model_pb2_grpc import NetlistModelServiceStub
from ansys.api.edb.v1.package_def_pb2_grpc import PackageDefServiceStub
from ansys.api.edb.v1.padstack_def_data_pb2_grpc import PadstackDefDataServiceStub
from ansys.api.edb.v1.padstack_def_pb2_grpc import PadstackDefServiceStub
from ansys.api.edb.v1.padstack_inst_term_pb2_grpc import PadstackInstanceTerminalServiceStub
from ansys.api.edb.v1.padstack_instance_pb2_grpc import PadstackInstanceServiceStub
from ansys.api.edb.v1.path_pb2_grpc import PathServiceStub
from ansys.api.edb.v1.pin_group_pb2_grpc import PinGroupServiceStub
from ansys.api.edb.v1.pin_group_term_pb2_grpc import PinGroupTerminalServiceStub
from ansys.api.edb.v1.pin_pair_model_pb2_grpc import PinPairModelServiceStub
from ansys.api.edb.v1.point_data_pb2_grpc import PointDataServiceStub
from ansys.api.edb.v1.point_term_pb2_grpc import PointTerminalServiceStub
from ansys.api.edb.v1.polygon_data_pb2_grpc import PolygonDataServiceStub
from ansys.api.edb.v1.polygon_pb2_grpc import PolygonServiceStub
from ansys.api.edb.v1.port_property_pb2_grpc import PortPropertyServiceStub
from ansys.api.edb.v1.primitive_instance_collection_pb2_grpc import PrimitiveInstanceCollectionServiceStub
from ansys.api.edb.v1.primitive_pb2_grpc import PrimitiveServiceStub
from ansys.api.edb.v1.q3d_simulation_settings_pb2_grpc import Q3DAdvancedMeshingSettingsServiceStub
from ansys.api.edb.v1.q3d_simulation_settings_pb2_grpc import Q3DAdvancedSettingsServiceStub
from ansys.api.edb.v1.q3d_simulation_settings_pb2_grpc import Q3DCGSettingsServiceStub
from ansys.api.edb.v1.q3d_simulation_settings_pb2_grpc import Q3DDCRLSettingsServiceStub
from ansys.api.edb.v1.q3d_simulation_settings_pb2_grpc import Q3DGeneralSettingsServiceStub
from ansys.api.edb.v1.q3d_simulation_settings_pb2_grpc import Q3DSettingsServiceStub
from ansys.api.edb.v1.r_tree_pb2_grpc import RTreeServiceStub
from ansys.api.edb.v1.raptor_x_simulation_settings_pb2_grpc import RaptorXAdvancedSettingsServiceStub
from ansys.api.edb.v1.raptor_x_simulation_settings_pb2_grpc import RaptorXGeneralSettingsServiceStub
from ansys.api.edb.v1.rectangle_pb2_grpc import RectangleServiceStub
from ansys.api.edb.v1.rlc_component_property_pb2_grpc import RLCComponentPropertyServiceStub
from ansys.api.edb.v1.s_parameter_model_pb2_grpc import SParameterModelServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAAdvancedSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAChannelComponentSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPADieConfigSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAExternalEnvSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAHotSpotComponentSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPANetSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAQ3DSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPASettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPASimulationSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAUnconnectedDiePinSettingsServiceStub
from ansys.api.edb.v1.si_wave_cpa_simulation_settings_pb2_grpc import SIWaveCPAVRMSettingsServiceStub
from ansys.api.edb.v1.si_wave_dcir_simulation_settings_pb2_grpc import SIWaveDCIRSimulationSettingsServiceStub
from ansys.api.edb.v1.si_wave_psi_simulation_settings_pb2_grpc import SIWavePSIGeneralSettingsServiceStub
from ansys.api.edb.v1.si_wave_psi_simulation_settings_pb2_grpc import SIWavePSINetProcessingSettingsServiceStub
from ansys.api.edb.v1.si_wave_psi_simulation_settings_pb2_grpc import SIWavePSIPowerGroundNetsServiceStub
from ansys.api.edb.v1.si_wave_psi_simulation_settings_pb2_grpc import SIWavePSISignalNetsSettingsServiceStub
from ansys.api.edb.v1.si_wave_simulation_settings_pb2_grpc import SIWaveAdvancedSettingsServiceStub
from ansys.api.edb.v1.si_wave_simulation_settings_pb2_grpc import SIWaveDCAdvancedSettingsServiceStub
from ansys.api.edb.v1.si_wave_simulation_settings_pb2_grpc import SIWaveDCSettingsServiceStub
from ansys.api.edb.v1.si_wave_simulation_settings_pb2_grpc import SIWaveGeneralSettingsServiceStub
from ansys.api.edb.v1.si_wave_simulation_settings_pb2_grpc import SIWaveSParameterSettingsServiceStub
from ansys.api.edb.v1.simulation_settings_pb2_grpc import AdvancedMeshingSettingsServiceStub
from ansys.api.edb.v1.simulation_settings_pb2_grpc import AdvancedSettingsServiceStub
from ansys.api.edb.v1.simulation_settings_pb2_grpc import SettingsOptionsServiceStub
from ansys.api.edb.v1.simulation_settings_pb2_grpc import SimulationSettingsServiceStub
from ansys.api.edb.v1.simulation_settings_pb2_grpc import SolverSettingsServiceStub
from ansys.api.edb.v1.simulation_setup_pb2_grpc import SimulationSetupServiceStub
from ansys.api.edb.v1.solder_ball_property_pb2_grpc import SolderBallPropertyServiceStub
from ansys.api.edb.v1.spice_model_pb2_grpc import SpiceModelServiceStub
from ansys.api.edb.v1.stackup_layer_pb2_grpc import StackupLayerServiceStub
from ansys.api.edb.v1.structure_3d_pb2_grpc import Structure3DServiceStub
from ansys.api.edb.v1.technology_def_pb2_grpc import TechnologyDefServiceStub
from ansys.api.edb.v1.term_inst_pb2_grpc import TerminalInstanceServiceStub
from ansys.api.edb.v1.term_inst_term_pb2_grpc import TerminalInstanceTerminalServiceStub
from ansys.api.edb.v1.term_pb2_grpc import TerminalServiceStub
from ansys.api.edb.v1.text_pb2_grpc import TextServiceStub
from ansys.api.edb.v1.transform_3d_pb2_grpc import Transform3DServiceStub
from ansys.api.edb.v1.transform_pb2_grpc import TransformServiceStub
from ansys.api.edb.v1.value_pb2_grpc import ValueServiceStub
from ansys.api.edb.v1.variable_server_pb2_grpc import VariableServerServiceStub
from ansys.api.edb.v1.via_group_pb2_grpc import ViaGroupServiceStub
from ansys.api.edb.v1.via_layer_pb2_grpc import ViaLayerServiceStub
from ansys.api.edb.v1.voltage_regulator_pb2_grpc import VoltageRegulatorServiceStub
from ansys.tools.common.cyberchannel import create_channel
import grpc

from ansys.edb.core.inner import LOGGER
from ansys.edb.core.inner.exceptions import EDBSessionException
from ansys.edb.core.inner.exceptions import ErrorCode
from ansys.edb.core.inner.interceptors import ExceptionInterceptor
from ansys.edb.core.inner.interceptors import IOInterceptor
from ansys.edb.core.inner.interceptors import SharedMemoryInterceptor
from ansys.edb.core.inner.shared_memory_transport import SharedMemoryTransport

DEFAULT_ADDRESS = "localhost"

# The session module singleton
MOD = modules[__name__]
MOD.current_session = None


class StubAccessor(object):
    """Provides a descriptor for assignig a specific stub to a model."""

    def __init__(self, stub_type: StubType):
        """Initialize a descriptor stub with a name and stub service.

        Parameters
        ----------
        stub_type : .StubType
        """
        self.__stub_name = stub_type.name

    def __get__(self, instance=None, owner=None):
        """Get the corresponding stub service if a session is active."""
        if MOD.current_session is not None:
            return MOD.current_session.stub(self.__stub_name)
        raise EDBSessionException(ErrorCode.NO_SESSIONS)


# Helper class for storing data used by the session
class _Session:
    def __init__(
        self,
        ip_address: str,
        port_num: int,
        ansys_em_root: str,
        dump_traffic_log: bool,
        use_shared_memory_ipc: bool = False,
    ):
        if MOD.current_session is not None:
            raise EDBSessionException(ErrorCode.STARTUP_MULTI_SESSIONS)

        self.ip_address = ip_address or DEFAULT_ADDRESS
        self.transport_mode = "wnua" if self._is_windows() else "uds"
        self.port_num = port_num or _find_available_port(check_uds=self._uses_uds())
        self.ansys_em_root = ansys_em_root
        self.channel = None
        self.local_server_proc = None
        self.stubs = None
        self.session = None
        self.rpc_counter = defaultdict(int) if dump_traffic_log else None
        self._shm_transport = None

        # Shared memory is only used when explicitly requested via
        # use_shared_memory_ipc=True and a local server is being launched.
        self.shared_memory = use_shared_memory_ipc and self.is_local() and ansys_em_root is not None
        if self.shared_memory:
            self._shm_name = f"edb_shm_{os.getpid()}"

        # Interceptors are set up in connect() after the transport mode
        # is finalised (shared-memory vs gRPC fallback).
        self.interceptors = None

    def __enter__(self):
        if MOD.current_session == self:
            self.connect()
            return self
        else:
            raise EDBSessionException(ErrorCode.STARTUP_MULTI_SESSIONS)

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def _initialize_stubs(self):
        self.stubs = {stub.name: stub.value(self.channel) for stub in StubType}

    @property
    def server_url(self) -> str:
        return "{}:{}".format(self.ip_address, self.port_num)

    @property
    def server_executable(self) -> str | None:
        if self.is_launch():
            return which(cmd="EDB_RPC_Server", path=self.ansys_em_root)
        else:
            return None

    def server_arguments(self) -> list[str]:
        args = []

        if self.shared_memory:
            args.append("-shm")
            args.append(self._shm_name)
            # Pass custom size if set via environment variable
            shm_size_env = os.environ.get("ANSYS_EDB_SHM_SIZE_MB")
            if shm_size_env:
                args.append("-shm_size")
                args.append(shm_size_env)

        if self.port_num is not None:
            args.append("-p")
            args.append(str(self.port_num))

        return args

    def stub(self, name: str):
        if self.is_active():
            return self.stubs.get(name)

    def is_active(self) -> bool:
        return self.channel is not None and self.stubs is not None

    def is_local(self) -> bool:
        return self.ip_address == "localhost"

    def is_launch(self) -> bool:
        return self.ansys_em_root is not None

    def _is_legacy_version(self) -> bool:
        bad_port_num = -1
        cmd = [self.server_executable, "-a", "bad_auth", "-p", str(bad_port_num)]

        result = subprocess.run(cmd, capture_output=True, text=True, check=False)  # nosec B603
        return result.stderr == f"Port number must be positive: {bad_port_num}"

    @staticmethod
    def _get_uds_folder() -> Path:
        def _get_env(env: str) -> str:
            return os.environ.get(env, "")

        uds_path = _get_env("AnsysEM_UDS")
        if uds_path:
            return Path(uds_path)
        home = _get_env("USERPROFILE")
        if not home:
            home = _get_env("HOME")
        return Path(home) / ".conn"

    @staticmethod
    def _get_uds_file_from_port_num(port_num: int):
        return str(_Session._get_uds_folder() / f"AnsysEMUDS{port_num}.sock")

    def _get_uds_file(self) -> str:
        return self._get_uds_file_from_port_num(self.port_num)

    @staticmethod
    def _is_windows():
        return system() == "Windows"

    def _check_for_legacy_server(self):
        is_launch = self.is_launch()
        is_launching_legacy_server = is_launch and self._is_legacy_version()
        is_attaching_to_legacy_nx_server = (
            not self._is_windows() and not is_launch and not os.path.exists(self._get_uds_file())
        )
        if is_launching_legacy_server or is_attaching_to_legacy_nx_server:
            self.transport_mode = "insecure"

    def _create_channel(self):
        if self.shared_memory:
            options = (("grpc.default_authority", "localhost"),)
            address = self.server_url
            return grpc.intercept_channel(grpc.insecure_channel(address, options=options), *self.interceptors)
        channel_params = {"transport_mode": self.transport_mode}
        if self._uses_uds():
            channel_params["uds_full_path"] = self._get_uds_file()
        else:
            channel_params["host"] = "localhost"
            channel_params["port"] = self.port_num
        return grpc.intercept_channel(create_channel(**channel_params), *self.interceptors)

    def _uses_uds(self):
        return self.transport_mode == "uds"

    def _setup_interceptors(self):
        """Create the interceptor chain based on the current transport mode."""
        if self.shared_memory:
            self.interceptors = [SharedMemoryInterceptor(LOGGER, self._shm_transport)]
        else:
            self.interceptors = [
                IOInterceptor(LOGGER, self.rpc_counter),
                ExceptionInterceptor(LOGGER),
            ]

    def connect(self):
        if self.is_active():
            return

        if self.is_launch():
            self.start_server()

        if self.shared_memory:
            if not self._try_connect_shared_memory():
                # Server doesn't support shared memory (old version).
                # Fall back to normal gRPC.
                self._fallback_to_grpc()

        self._setup_interceptors()
        self.channel = self._create_channel()
        self._initialize_stubs()

    def _try_connect_shared_memory(self) -> bool:
        """Attempt to attach to the server's shared memory region.

        Returns True on success, False if the region doesn't exist
        (indicating an older server without shared-memory support).
        """
        try:
            self._shm_transport = SharedMemoryTransport(self._shm_name, server_process=self.local_server_proc)
            self._shm_transport.connect()
            return True
        except FileNotFoundError:
            # The server didn't create the shared-memory region.
            self._shm_transport = None
            return False

    def _fallback_to_grpc(self):
        """Disable shared-memory mode and warn the user."""
        self.shared_memory = False
        LOGGER.warning(
            "The installed EDB_RPC_Server does not support shared-memory IPC. "
            "Falling back to standard gRPC communication. "
            "Update to the latest version of AEDT for improved performance.",
            stacklevel=3,
        )

    def disconnect(self):
        if self.rpc_counter is not None:
            print("pyedb-core session traffic:" + os.linesep + json.dumps(self.rpc_counter, indent=4))
        if self.stubs is not None:
            self.stubs = None

        if self.channel is not None:
            self.channel.close()
            self.channel = None

        if self._shm_transport is not None:
            # Signal the server to shut down before disconnecting
            try:
                self._shm_transport.shutdown()
            except Exception as e:
                LOGGER.warning(f"Could not signal the server to shut down before disconnecting: {e}")

            self._shm_transport.disconnect()
            self._shm_transport = None

        if MOD.current_session == self:
            MOD.current_session = None

        if self.is_launch():
            self.stop_server()
            self.clean_up_uds_file()

    def start_server(self):
        if not self.is_local():
            return None

        if not self.is_launch():
            return None

        if self.server_executable is None:
            raise EDBSessionException(ErrorCode.STARTUP_NO_EXECUTABLE)

        cmd = [self.server_executable] + self.server_arguments()

        try:
            self.local_server_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)  # nosec B603
        except Exception as e:
            self.disconnect()
            raise EDBSessionException(ErrorCode.STARTUP_UNEXPECTED, e)

        self.wait_server_ready()

    def wait_server_ready(self):
        """Wait for the server to say it successfully started up."""
        local_server_proc_output = self.local_server_proc.stdout.readline()
        stdout = local_server_proc_output.decode().rstrip()

        # The server always prints "Server listening on <address>" when ready.
        if not stdout.startswith("Server listening on"):
            try:
                print("Local server failed to start properly. Trying to shut down gracefully...")
                if self.local_server_proc.wait(10):
                    self._on_server_startup_error()
            except subprocess.TimeoutExpired:
                raise EDBSessionException(ErrorCode.STARTUP_TIMEOUT, stdout)
            finally:
                self.disconnect()

    def _on_server_startup_error(self):
        # Check if the server process has exited
        if not self.local_server_proc.poll():
            return

        # Get the return code in a usable format
        ret_code = self.local_server_proc.returncode
        ret_code = ret_code if ret_code < 0 else unpack("i", pack("I", ret_code))[0]

        code = (
            ErrorCode.STARTUP_FAILURE_EDB
            if ret_code == -1
            else ErrorCode.STARTUP_FAILURE_LICENSE
            if ret_code == -2
            else ErrorCode.STARTUP_FAILURE
        )
        raise EDBSessionException(code)

    def stop_server(self):
        if self.local_server_proc and not self.local_server_proc.poll():
            self.local_server_proc.terminate()
            self.local_server_proc.wait()
        self.local_server_proc = None

    def clean_up_uds_file(self):
        if not self._uses_uds() or not self.is_launch():
            return
        uds_file_path = self._get_uds_file()
        if os.path.exists(uds_file_path):
            try:
                os.remove(uds_file_path)
            except OSError as e:
                LOGGER.warning(f"Warning: Could not remove socket file {uds_file_path}: {e}")


class StubType(Enum):
    """Provides an enum representing available service stub types."""

    cell = CellServiceStub
    database = DatabaseServiceStub
    layer_collection = LayerCollectionServiceStub
    layer = LayerServiceStub
    stackup_layer = StackupLayerServiceStub
    via_layer = ViaLayerServiceStub
    layout = LayoutServiceStub
    material = MaterialDefServiceStub
    net = NetServiceStub
    primitive = PrimitiveServiceStub
    polygon = PolygonServiceStub
    polygon_data = PolygonDataServiceStub
    path = PathServiceStub
    rectangle = RectangleServiceStub
    via_group = ViaGroupServiceStub
    circle = CircleServiceStub
    technology = TechnologyDefServiceStub
    text = TextServiceStub
    terminal = TerminalServiceStub
    terminal_instance = TerminalInstanceServiceStub
    terminal_instance_terminal = TerminalInstanceTerminalServiceStub
    bundle_terminal = BundleTerminalServiceStub
    edge = EdgeServiceStub
    edge_terminal = EdgeTerminalServiceStub
    point_terminal = PointTerminalServiceStub
    padstack_instance_terminal = PadstackInstanceTerminalServiceStub
    pin_group = PinGroupServiceStub
    pin_group_terminal = PinGroupTerminalServiceStub
    bondwire = BondwireServiceStub
    bondwire_def = BondwireDefServiceStub
    apd_bondwire_def = ApdBondwireDefServiceStub
    jedec4_bondwire_def = Jedec4BondwireDefServiceStub
    jedec5_bondwire_def = Jedec5BondwireDefServiceStub
    padstack_def = PadstackDefServiceStub
    value = ValueServiceStub
    variable_server = VariableServerServiceStub
    cell_instance = CellInstanceServiceStub
    inst_array = InstArrayServiceStub
    hierarchy_obj = HierarchyObjectServiceStub
    group = GroupServiceStub
    netclass = NetClassServiceStub
    layer_map = LayerMapServiceStub
    point_data = PointDataServiceStub
    arc_data = ArcDataServiceStub
    padstack_instance = PadstackInstanceServiceStub
    voltage_regulator = VoltageRegulatorServiceStub
    connectable = ConnectableServiceStub
    component_group = ComponentGroupServiceStub
    layout_obj = LayoutObjServiceStub
    structure3d = Structure3DServiceStub
    layout_instance = LayoutInstanceServiceStub
    layout_instance_context = LayoutInstanceContextServiceStub
    layout_obj_instance = LayoutObjInstanceServiceStub
    layout_obj_instance_geometry = LayoutObjInstanceGeometryServiceStub
    layout_obj_instance_2d_geometry = LayoutObjInstance2DGeometryServiceStub
    layout_obj_instance_3d_geometry = LayoutObjInstance3DGeometryServiceStub
    component_def = ComponentDefServiceStub
    component_pin = ComponentPinServiceStub
    component_model = ComponentModelServiceStub
    nport_component_model = NPortComponentModelServiceStub
    dyn_link_component_model = DynamicLinkComponentModelServiceStub
    extended_net = ExtendedNetServiceStub
    padstack_def_data = PadstackDefDataServiceStub
    differential_pair = DifferentialPairServiceStub
    solder_ball_property = SolderBallPropertyServiceStub
    component_property = ComponentPropertyServiceStub
    ic_component_property = ICComponentPropertyServiceStub
    die_property = DiePropertyServiceStub
    port_property = PortPropertyServiceStub
    dataset_def = DatasetDefServiceStub
    package_def = PackageDefServiceStub
    dielectric_material_model = DielectricMaterialModelServiceStub
    debye_model = DebyeModelServiceStub
    multipole_debye_model = MultipoleDebyeModelServiceStub
    djordecvic_sarkar_model = DjordjecvicSarkarModelServiceStub
    mcad_model = McadModelServiceStub
    material_property_thermal_modifier = MaterialPropertyThermalModifierServiceStub
    r_tree = RTreeServiceStub
    pin_pair_model = PinPairModelServiceStub
    board_bend_def = BoardBendDefServiceStub
    sparameter_model = SParameterModelServiceStub
    spice_model = SpiceModelServiceStub
    netlist_model = NetlistModelServiceStub
    model = ModelServiceStub
    transform = TransformServiceStub
    io_component_property = IOComponentPropertyServiceStub
    rlc_component_property = RLCComponentPropertyServiceStub
    transform3d = Transform3DServiceStub
    hfss_general_sim_settings = HFSSGeneralSettingsServiceStub
    hfss_options_sim_settings = HFSSOptionsSettingsServiceStub
    hfss_advanced_sim_settings = HFSSAdvancedSettingsServiceStub
    hfss_advanced_sim_meshing_settings = HFSSAdvancedMeshingSettingsServiceStub
    hfss_solver_sim_settings = HFSSSolverSettingsServiceStub
    hfss_dcr_sim_settings = DCRSettingsServiceStub
    hfss_sim_setup = HfssSimulationSetupServiceStub
    hfss_pi_general_sim_settings = HFSSPIGeneralSettingsServiceStub
    hfss_pi_advanced_sim_settings = HFSSPIAdvancedSettingsServiceStub
    hfss_pi_solver_sim_settings = HFSSPISolverSettingsServiceStub
    siwave_psi_general_sim_settings = SIWavePSIGeneralSettingsServiceStub
    siwave_psi_net_processing_sim_settings = SIWavePSINetProcessingSettingsServiceStub
    siwave_psi_power_ground_sim_settings = SIWavePSIPowerGroundNetsServiceStub
    siwave_psi_signal_nets_sim_settings = SIWavePSISignalNetsSettingsServiceStub
    sim_setup = SimulationSetupServiceStub
    sim_settings = SimulationSettingsServiceStub
    sim_settings_options = SettingsOptionsServiceStub
    advanced_sim_settings = AdvancedSettingsServiceStub
    advanced_mesh_sim_settings = AdvancedMeshingSettingsServiceStub
    solver_sim_settings = SolverSettingsServiceStub
    siwave_general_sim_settings = SIWaveGeneralSettingsServiceStub
    siwave_advanced_sim_settings = SIWaveAdvancedSettingsServiceStub
    siwave_dc_sim_settings = SIWaveDCSettingsServiceStub
    siwave_dc_advanced_sim_settings = SIWaveDCAdvancedSettingsServiceStub
    siwave_s_param_sim_settings = SIWaveSParameterSettingsServiceStub
    siwave_dcir_sim_settings = SIWaveDCIRSimulationSettingsServiceStub
    raptor_x_general_sim_settings = RaptorXGeneralSettingsServiceStub
    raptor_x_adv_sim_settings = RaptorXAdvancedSettingsServiceStub
    layout_component = LayoutComponentServiceStub
    io_manager = IOManagerServiceStub
    primitive_instance_collection = PrimitiveInstanceCollectionServiceStub
    edb_error_manager = EDBErrorManagerServiceStub
    q3d_advanced_sim_settings = Q3DAdvancedSettingsServiceStub
    q3d_advanced_meshing_sim_settings = Q3DAdvancedMeshingSettingsServiceStub
    q3d_cg_sim_settings = Q3DCGSettingsServiceStub
    q3d_dcrl_sim_settings = Q3DDCRLSettingsServiceStub
    q3d_general_sim_settings = Q3DGeneralSettingsServiceStub
    q3d_sim_settings = Q3DSettingsServiceStub
    siwave_cpa_sim_settings = SIWaveCPASimulationSettingsServiceStub
    siwave_cpa_settings = SIWaveCPASettingsServiceStub
    siwave_cpa_advanced_settings = SIWaveCPAAdvancedSettingsServiceStub
    siwave_cpa_q3d_settings = SIWaveCPAQ3DSettingsServiceStub
    siwave_cpa_net_settings = SIWaveCPANetSettingsServiceStub
    siwave_cpa_external_env_settings = SIWaveCPAExternalEnvSettingsServiceStub
    siwave_cpa_die_config_settings = SIWaveCPADieConfigSettingsServiceStub
    siwave_cpa_channel_component_settings = SIWaveCPAChannelComponentSettingsServiceStub
    siwave_cpa_vrm_settings = SIWaveCPAVRMSettingsServiceStub
    siwave_cpa_unconnected_die_pin_settings = SIWaveCPAUnconnectedDiePinSettingsServiceStub
    siwave_cpa_hot_spot_component_settings = SIWaveCPAHotSpotComponentSettingsServiceStub


def attach_session(ip_address: str | None = None, port_num: int = 50051, dump_traffic_log: bool = False):
    """Attach a session to a port running the EDB API server.

    Parameters
    ----------
    ip_address : str or None, default: None
        IP address of the machine that is running the server. The default is ``None``,
        in which case localhost is used.
    port_num : int, default: 50051
        Port number that the server is listening on.
    dump_traffic_log : bool, default: False
        Flag indicating if the network traffic log should be dumped when the session is disconnected.
    """
    MOD.current_session = _Session(ip_address, port_num, None, dump_traffic_log)
    MOD.current_session.connect()
    return MOD.current_session


def launch_session(
    ansys_em_root: str,
    port_num: int | None = None,
    dump_traffic_log: bool = False,
    use_shared_memory_ipc: bool = False,
):
    r"""Launch a local session to an EDB API server.

    The session must be manually disconnected after use by calling session.disconnect()

    Parameters
    ----------
    ansys_em_root : str
        Directory where the ``EDB_RPC_Server.exe`` file is installed.
    port_num : int or None, default: None
        Port number to listen on. The default is ``None``, in which case a port in [50051, 60000]
        is selected.
    dump_traffic_log : bool, default: False
        Flag indicating if the network traffic log should be dumped when the session is disconnected.
    use_shared_memory_ipc : bool, default: False
        Flag indicating if shared-memory IPC should be used for client/server communication.
        When ``True``, data is transferred via a shared memory region instead of over the network,
        which can significantly boost performance for large data transfers.
        If the installed server does not support shared memory, the session falls back to standard
        gRPC communication automatically.

    Examples
    --------
    Create a session and then disconnect it

    >>> session = launch_session("C:\\Program Files\\AnsysEM\\v231\\Win64", 50051)
    >>> # program goes here
    >>> session.disconnect()
    """
    ip_address = None  # remote launch is not supported yet

    try:
        _ensure_session(ansys_em_root, port_num, ip_address, dump_traffic_log, use_shared_memory_ipc)
        return MOD.current_session
    except Exception as e:  # noqa
        if MOD.current_session is not None:
            MOD.current_session.disconnect()
        raise


@contextmanager
def session(
    ansys_em_root: str,
    port_num: int | None = None,
    ip_address: str | None = None,
    dump_traffic_log: bool = False,
    use_shared_memory_ipc: bool = False,
):
    r"""Launch a local session to an EDB API server in a context manager.

    Parameters
    ----------
    ansys_em_root : str
        Directory where the ``EDB_RPC_Server.exe`` file is installed.
    port_num : int or None, default: None
        Port number to listen on. The default is ``None``, in which case a port in [50051, 60000]
        is selected.
    ip_address : str or None, default: None
        IP address where the server executable file is running. The default is ``None``, in which
        case localhost is used.

        .. note::
           This parameter is currently not supported. In future releases, this parameter is to
           support remotely running the API on another machine.
    dump_traffic_log : bool, default: False
        Flag indicating if the network traffic log should be dumped when the session is disconnected.
    use_shared_memory_ipc : bool, default: False
        Flag indicating if shared-memory IPC should be used for client/server communication.
        When ``True``, data is transferred via a shared memory region instead of over the network,
        which can significantly boost performance for large data transfers.
        If the installed server does not support shared memory, the session falls back to standard
        gRPC communication automatically.

    Examples
    --------
    Create a session that automatically disconnects when it goes out of scope.

    >>> with session("C:\\Program Files\\AnsysEM\\v231\\Win64", 50051):
    >>> # program goes here
    """
    try:
        _ensure_session(ansys_em_root, port_num, ip_address, dump_traffic_log, use_shared_memory_ipc)
        yield
    except EDBSessionException:
        raise
    except Exception as e:  # noqa
        raise
    finally:
        MOD.current_session.disconnect()


def get_layer_collection_stub() -> LayerCollectionServiceStub:
    """Get the layer collection stub.

    Returns
    -------
    .LayerCollectionServiceStub
    """
    return StubAccessor(StubType.layer_collection).__get__()


def get_stackup_layer_stub() -> StackupLayerServiceStub:
    """Get the stackup layer stub.

    Returns
    -------
    .StackupLayerServiceStub
    """
    return StubAccessor(StubType.stackup_layer).__get__()


def get_via_layer_stub() -> ViaLayerServiceStub:
    """Get the via layer stub.

    Returns
    -------
    .ViaLayerServiceStub
    """
    return StubAccessor(StubType.via_layer).__get__()


def get_variable_server_stub() -> VariableServerServiceStub:
    """Get the variable server stub.

    Returns
    -------
    .VariableServerServiceStub
    """
    return StubAccessor(StubType.variable_server).__get__()


def is_in_memory() -> bool:
    """Check if the active session is operating in in-memory mode.

    Returns
    -------
    bool
        ``True`` if the current session is an in-memory session, ``False`` otherwise.
    """
    return MOD.current_session is not None and MOD.current_session.shared_memory


def get_current_session() -> _Session | None:
    """Get the currently active session, if any.

    Returns
    -------
    ._Session or None
        Currently active session, or ``None`` if no session is active.
    """
    return MOD.current_session


def _ensure_session(
    ansys_em_root: str,
    port_num: int,
    ip_address: str | None,
    dump_traffic_log: bool,
    use_shared_memory_ipc: bool = False,
):
    """Check for a running local session and create one if it doesn't exist.

    Parameters
    ----------
    ansys_em_root : str
        Directory where the ``EDB_RPC_Server.exe`` file is installed.
    port_num : int
        Port number to listen on.
    ip_address : str or None
        IP address where the server executable file is running.
    dump_traffic_log : bool
        Flag indicating if the network traffic log should be dumped when the session is disconnected.
    use_shared_memory_ipc : bool, default: False
        Flag indicating if shared-memory IPC should be used for client/server communication.
    """
    if MOD.current_session is not None:
        if (MOD.current_session.port_num) != port_num:
            raise EDBSessionException(ErrorCode.STARTUP_MULTI_SESSIONS)
    else:
        MOD.current_session = _Session(ip_address, port_num, ansys_em_root, dump_traffic_log, use_shared_memory_ipc)
        MOD.current_session.connect()


def _find_available_port(
    interface: str = None, start_port: int = 50051, end_port: int = 60000, check_uds: bool = False
) -> int:
    """Find an available port in the given range.

    Parameters
    ----------
    interface : str, default: :data:`DEFAULT_ADDRESS`
        Interface to check for available ports.
    start_port : int, default: ``50051``
        First port number to check.
    end_port : int, default: ``60000``
        Last port number to check.
    check_uds : bool, default: False
        Check uds socket files to see if a port is in use by another server.

    Returns
    -------
    int
        First available port in the range.
    """
    for port in range(start_port, end_port):
        if check_uds and os.path.exists(_Session._get_uds_file_from_port_num(port)):
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex((interface or DEFAULT_ADDRESS, port)) == errno.ECONNREFUSED:
                return port
    raise RuntimeError("No available ports found")
