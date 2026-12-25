#!/usr/bin/env python3
# -*- python -*-

# Copyright (C) 2004-2023 Intel Corporation.
# SPDX-License-Identifier: MIT
# 

import sys
import os
import re
import copy
import shutil
import platform

# set the SDE_BUILD_KIT environment variable to point to the root directory
# containing the sde package.
# addpend the directories containing the mbuild package and the build_kit.py file
# to the python path

if not 'SDE_BUILD_KIT' in os.environ:
    dir = os.path.dirname(os.path.abspath(__file__))
    sde_bk_dir = os.path.dirname(os.path.dirname(os.path.dirname(dir)))
    os.environ['SDE_BUILD_KIT'] = sde_bk_dir
    sys.path.append(os.path.join(sde_bk_dir, 'pinkit', 'sde-example'))
    sys.path.append(os.path.join(sde_bk_dir, 'pinkit', 'sde-example', 'mbuild'))

import mbuild
import build_kit


def add_link_libs(env):
    # Support PIN CRT link
    if env.on_linux():
        env['LIBS'] += ' -lpinplay -lpin -lzlib -lbz2 ' 
        # Add internal libs if exists
        if os.path.exists(os.path.join(pinplay_link_dir,'libxml2'+env['LIBEXT'])):       
            env['LIBS'] += ' -larchxml -lxml2 '

    elif env.on_windows():
        env['LIBS'] += ' libpinplay%(LIBEXT)s'
        env['LIBS'] += ' bz2%(LIBEXT)s'
        env['LIBS'] += ' zlib%(LIBEXT)s'
        if os.path.exists(os.path.join(pinplay_link_dir,'xml2'+env['LIBEXT'])):     
            # Add internal libs if exists               
            env['LIBS'] += ' xml2%(LIBEXT)s'
            env['LIBS'] += ' libarchxml%(LIBEXT)s'
        
    else:
        mbuild.die('no supported OS')
    
env = mbuild.env_t()
    
build_kit.early_init(env,build_kit=True)

# pin 4.5 and newer are built with a newer toolchain: the gcc that comes with
# the clang toolchain on linux and MSVS 18 on windows
pin_kit_dir = os.path.join(os.environ['SDE_BUILD_KIT'], 'pinkit')
pin_version = build_kit.pin_kit_version(pin_kit_dir)
new_toolchain = (pin_version != None and
                 pin_version >= build_kit.pin_clang_min_version)
mbuild.msgb("PIN KIT VERSION", str(pin_version))

if env.on_windows():
   # clang-cl is used with both toolchains, it is taken from MSVS 18 for
   # pin 4.5 and newer and from MSVS 17 for older pin versions
   msvs_version = '18' if new_toolchain else '17'
   # Add clang tools definitions
   env['clang-cl']=True
   # Add clang tools definitions
   if msvs_version == '18':
       clang_path = "C:\\tools\\LLVM_22.1.8\\bin"
       if not os.path.exists(clang_path):
           mbuild.die("Could not find LLVM toolchain path")
   else:
       clang_which = shutil.which('clang-cl.exe')
       if clang_which != None and clang_which != '':
           clang_path = clang_which[:clang_which.find('clang-cl.exe')]
       else:
           clang_path = "C:\\tools\\LLVM\\bin"
       if not os.path.exists(clang_path):
           mbuild.die("Could not find LLVM toolchain path")

   os.environ["PATH"] = clang_path +";" + os.environ["PATH"]
   compiler_path = '"'+os.path.join(clang_path,'clang-cl.exe')+'"'
   linker_path = '"'+os.path.join(clang_path,'lld-link.exe')+'"'
   mbuild.msgb("COMPILER_PATH",compiler_path)
   mbuild.msgb("LINKER_PATH",linker_path)
   env.parse_args({'shared':True,'cc':compiler_path,'cxx':compiler_path,
                   'linker':linker_path,'msvs_version':msvs_version})
else:    
   env.parse_args({'shared':True})
   if new_toolchain:
       # The pin-gcc/pin-g++ wrappers are gcc, so no clang flags. Pin 4.5 and
       # newer need the gcc that comes with the clang toolchain.
       if not build_kit.find_clang_toolchain(env):
           mbuild.die("Could not find the gcc toolchain required by pin 4.5 " +
                      "and newer")
       env['sde_use_clang'] = False
       env['toolchain'] = mbuild.join(env['clang_gcc_toolchain'], 'bin') + '/'
   
env['gcc_spec'] = False
build_kit.late_init(env, gcc_spec=False)

if 'clean' in env['targets']:
    mbuild.remove_tree(env['build_dir'])
    sys.exit(0)
env['build_dir'] = 'obj-{0:s}'.format(env['pin_arch'])
mbuild.cmkdir(env['build_dir'])

# Determine architecture
if env['host_cpu'] == 'x86-64':
    env['arch'] = 'intel64'
else:
    env['arch'] = 'ia32'  

# Set include and link dirs 
pinplay_include_dir = os.path.join(os.environ['SDE_BUILD_KIT'],'pinkit','pinplay','include')
instlib_include_dir = os.path.join(os.environ['SDE_BUILD_KIT'],'pinkit','source',
                                                                'tools','InstLib')
pinplay_link_dir = os.path.join(os.environ['SDE_BUILD_KIT'],'pinkit','pinplay',env['arch'])
example_link_dir = os.path.join(os.environ['SDE_BUILD_KIT'], 'pinkit','sde-example',
                                                             'lib',env['arch'])
pin_lib_dir = os.path.join(os.environ['SDE_BUILD_KIT'],env['arch'],'pin_lib')    
pin_crt_dir = os.path.join(os.environ['SDE_BUILD_KIT'],'pinkit',env['arch'],'pinrt','lib')

####################################################
# Start to collect info for the build 
#   by adding stuff to the dag.
####################################################
dag = mbuild.dag_t(env=env)

# Tools
tools = ['example','agen-example','example-replay',
         'controller-example','reg-example', 'example-procinfo',
         'example-zlib', 'amx-example','pcregions_control',
         'apx-example' ]
if env.on_linux():
    tools.extend(['looppoint','loop-tracker','loop-profiler'])     

# Standalone programs
programs = {}
if env.on_linux():
    programs = ['dcfg-reader']

# Always support pinplay
mbuild.msgb('PINPLAY IS BEING USED')
env.add_define('PINPLAY')
env.add_include_dir(pinplay_include_dir)
env.add_include_dir(instlib_include_dir)
env.add_link_dir(pinplay_link_dir)
env.add_link_dir(example_link_dir)
add_link_libs(env)

# Support PIN CRT
env.add_link_dir(pin_lib_dir)
env.add_link_dir(pin_crt_dir)
if env.on_linux():
    env['LINKFLAGS'] += ' -Wl,--hash-style=sysv '
    env['LINKFLAGS'] += ' -Wl,--rpath,\$ORIGIN/../../../../%(arch)s/pin_lib:\$ORIGIN/../../../../%(arch)s/xed_lib:\$ORIGIN/pin_lib:\$ORIGIN/xed_lib'

# Tools sources
tool_sources = {}
tool_sources['example'] =  ['example.cpp']
tool_sources['agen-example'] =  ['agen-example.cpp']
tool_sources['example-replay'] =  ['example-replay.cpp']
tool_sources['example-procinfo'] =  ['example-procinfo.cpp']
tool_sources['controller-example'] =  ['controller-example.cpp']
tool_sources['reg-example'] =  ['reg-example.cpp']
tool_sources['amx-example'] =  ['amx-example.cpp']
tool_sources['apx-example'] =  ['apx-example.cpp']
tool_sources['example-zlib'] =  ['example-zlib.cpp']
tool_sources['pcregions_control'] =  ['pcregions_control.cpp']
if env.on_linux():
    tool_sources['looppoint'] =  ['looppoint.cpp']
    tool_sources['loop-tracker'] =  ['loop-tracker.cpp']
    tool_sources['loop-profiler'] =  ['loop-profiler.cpp']

# Programs sources
programs_sources = {}
if env.on_linux():
    programs_sources['dcfg-reader'] =  ['dcfg-reader.cpp']

# Setup pin-gcc
pinrt_bin_dir = os.path.join(os.environ['SDE_BUILD_KIT'],'pinkit',env['arch'],'pinrt','bin')    
env['toolchain']      =  pinrt_bin_dir + "/"
env['CC_COMPILER']    =  'pin-gcc'
env['CXX_COMPILER']   =  'pin-g++'
env['LINKER']         =  'pin-g++'   

if new_toolchain and env.on_linux():
    # the pin-gcc/pin-g++ wrappers use PIN_WRAPPER_COMPILER
    wrapper_compiler = os.path.join(env['clang_gcc_toolchain'], 'bin', 'gcc')
    os.environ['PIN_WRAPPER_COMPILER'] = wrapper_compiler
    mbuild.msgb("PIN_WRAPPER_COMPILER", wrapper_compiler)
    if env['clang_sysroot']:
        # the newer gcc has its own sysroot. The link is done with -nostdlib so
        # the linker needs an explicit search path to resolve the system
        # libraries needed by the shared libraries of the kit.
        sysroot_lib = 'lib64' if env['arch'] == 'intel64' else 'lib'
        env['LINKFLAGS'] += ' -Wl,-rpath-link,{0}/{1} '.format(
                                            env['clang_sysroot'], sysroot_lib)

# Build tools
for tool in tools:
    objs = []
    for s in tool_sources[tool]:
        if not os.path.exists(s):
            mbuild.msgb('SKIP', 'tool %s was not found' %(s))
            continue
        if s.endswith('.cpp'):
            cmd = dag.add(env, env.cxx_compile( s ))
        elif s.endswith('.c'):
            cmd = dag.add(env, env.cc_compile( s ))
        elif s.endswith('.s'):
            cmd = dag.add(env, env.cc_assemble( s ))
        else:
            mbuild.die("Do not know hot to compile file: %s" % (s))
        objs.extend(cmd.targets)

    # Support PIN CRT - add crtbeginS objects
    if env.on_windows():
        all_objs = [mbuild.join(pin_crt_dir,'crtbeginS.obj'),
                    mbuild.join(pin_crt_dir,'stdlib_new_delete.obj')]
        if new_toolchain:
            all_objs += [mbuild.join(pin_crt_dir,'abort_message.obj')]
        all_objs.extend(objs)
        objs = all_objs

    toolname = tool + "%(pintool_suffix)s" 

    cmd2 = dag.add(env, env.dynamic_lib(objs, toolname, relocate=True))

# Create environment for standalone as well
# replace pin standalone lib
env_sa = copy.deepcopy(env)
env_sa['LIBS'] = env_sa['LIBS'].replace(' -lpin ',' -lsapin ')
env_sa['LINK'] =  os.path.join(pinrt_bin_dir,'pin-g++')   
env_sa.add_define('SDE_STANDALONE_PROGRAM')       
            
# Build programs
for program in programs:
    objs = []
    for s in programs_sources[program]:
        if not os.path.exists(s):
            mbuild.msgb('SKIP', 'program %s was not found' %(s))
            continue
        if s.endswith('.cpp'):
            cmd = dag.add(env_sa, env.cxx_compile( s ))
        elif s.endswith('.c'):
            cmd = dag.add(env_sa, env.cc_compile( s ))
        elif s.endswith('.s'):
            cmd = dag.add(env_sa, env.cc_assemble( s ))
        else:
            mbuild.die("Do not know hot to compile file: %s" % (s))
        objs.extend(cmd.targets)  
       
    target = program + '.exe'      
    cmd2 = dag.add(env_sa, env_sa.link(objs, target, relocate=True))       

####################################################
# Do the build based on the dag
####################################################
work_queue = mbuild.work_queue_t(env['jobs'])
okay = work_queue.build(dag)
if not okay:
    mbuild.die("build failed")
mbuild.msgb("SUCCESS")
