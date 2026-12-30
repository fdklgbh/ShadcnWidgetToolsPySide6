# ============================================================================
# 为 PySide6 生成 ShadcnWidgetTools 的 Python 绑定模块（shiboken6）
#
# 1) pip install PySide6==<ver> shiboken6-generator==<同一版本>
# 2) 用与 PySide6 完全相同的 Qt 版本（MSVC 2022 x64）编译安装 ShadcnWidgetTools
# 3) cmake -S bindings/pyside6 -B build/pyside-binding -G Ninja
#          -DCMAKE_BUILD_TYPE=Release
#          -DSHADCN_PY_QT_DIR=D:/Qt/6.10.1/msvc2022_64
#          -DSHADCN_PY_INSTALL_DIR=<repo>/install/pyside610
#          "-DSHADCN_PY_CLASSES=ShadTheme;ShadButton;ShadCard;ShadBadge;ShadLabel;ShadSwitch"
#    cmake --build build/pyside-binding
#
# 产物：build/pyside-binding/ShadcnWidgetTools.pyd
# ============================================================================
cmake_minimum_required(VERSION 3.21)
project(ShadcnWidgetToolsPy LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(SHADCN_PY_QT_DIR "" CACHE PATH "与 PySide6 版本一致的 Qt SDK 目录")
set(SHADCN_PY_INSTALL_DIR "" CACHE PATH "ShadcnWidgetTools 安装前缀（含 include/lib/cmake）")
set(SHADCN_PY_CLASSES "ShadTheme;ShadButton;ShadCard;ShadBadge;ShadLabel;ShadSwitch" CACHE STRING "要暴露的类名列表")
# 推荐：用 scripts/gen_pyside_classlist.py 扫描头文件生成清单后通过本变量传入，不再手写白名单
set(SHADCN_PY_CLASSES_FILE "" CACHE FILEPATH "类名清单文件（gen_pyside_classlist.py 生成），优先于 SHADCN_PY_CLASSES")
set(SHADCN_PY_OPTIONAL_HEADER_DIRS "" CACHE STRING "可选静态绑定模块的公开头文件目录列表（分号分隔，不随 core 安装）")
set(SHADCN_PY_OPTIONAL_LIBRARIES "" CACHE STRING "与头文件目录一一对应的可选静态库列表（分号分隔）")

if(NOT SHADCN_PY_INSTALL_DIR)
    message(FATAL_ERROR "必须指定 -DSHADCN_PY_INSTALL_DIR=<ShadcnWidgetTools 安装前缀>")
endif()
if(SHADCN_PY_QT_DIR)
    list(PREPEND CMAKE_PREFIX_PATH "${SHADCN_PY_QT_DIR}")
endif()
list(APPEND CMAKE_PREFIX_PATH "${SHADCN_PY_INSTALL_DIR}")

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets Network Svg)
find_package(Python COMPONENTS Interpreter Development REQUIRED)
find_package(Shiboken6Tools REQUIRED)
find_package(ShadcnWidgetTools REQUIRED)

if(NOT PYSIDE_TYPESYSTEMS)
    execute_process(
        COMMAND "${Python_EXECUTABLE}" -c
                "import PySide6, os; print(os.path.join(os.path.dirname(PySide6.__file__), 'typesystems'))"
        OUTPUT_VARIABLE PYSIDE_TYPESYSTEMS
        OUTPUT_STRIP_TRAILING_WHITESPACE)
endif()
message(STATUS "PYSIDE_TYPESYSTEMS = ${PYSIDE_TYPESYSTEMS}")

set(SHADCN_PY_HEADER_DIR "${SHADCN_PY_INSTALL_DIR}/include/ShadcnWidgetTools")
set(SHADCN_PY_GEN_DIR "${CMAKE_CURRENT_BINARY_DIR}/gen")

# 1) 生成 global.h + typesystem（扫描头文件，自动补齐枚举命名空间）
if(SHADCN_PY_CLASSES_FILE)
    set(SHADCN_PY_CLASS_ARGS --classes-file "${SHADCN_PY_CLASSES_FILE}")
else()
    set(SHADCN_PY_CLASS_ARGS --classes ${SHADCN_PY_CLASSES})
endif()
set(SHADCN_PY_EXTRA_HEADER_ARGS)
set(SHADCN_PY_EXTRA_INCLUDE_ARGS)
list(LENGTH SHADCN_PY_OPTIONAL_HEADER_DIRS optional_header_count)
list(LENGTH SHADCN_PY_OPTIONAL_LIBRARIES optional_library_count)
if(NOT optional_header_count EQUAL optional_library_count)
    message(FATAL_ERROR "SHADCN_PY_OPTIONAL_HEADER_DIRS 与 SHADCN_PY_OPTIONAL_LIBRARIES 必须一一对应")
endif()
foreach(optional_header_dir IN LISTS SHADCN_PY_OPTIONAL_HEADER_DIRS)
    if(NOT IS_DIRECTORY "${optional_header_dir}")
        message(FATAL_ERROR "未找到可选绑定的头文件目录：${optional_header_dir}")
    endif()
    list(APPEND SHADCN_PY_EXTRA_HEADER_ARGS --extra-header-dir "${optional_header_dir}")
    list(APPEND SHADCN_PY_EXTRA_INCLUDE_ARGS "-I${optional_header_dir}")
endforeach()
foreach(optional_library IN LISTS SHADCN_PY_OPTIONAL_LIBRARIES)
    if(NOT EXISTS "${optional_library}")
        message(FATAL_ERROR "未找到可选绑定的静态库：${optional_library}")
    endif()
endforeach()
execute_process(
    COMMAND "${Python_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/gen_pyside_typesystem.py"
            --header-dir "${SHADCN_PY_HEADER_DIR}"
            --out-dir "${SHADCN_PY_GEN_DIR}"
            ${SHADCN_PY_EXTRA_HEADER_ARGS}
            ${SHADCN_PY_CLASS_ARGS}
    RESULT_VARIABLE gen_result)
if(NOT gen_result EQUAL 0)
    message(FATAL_ERROR "gen_pyside_typesystem.py 执行失败（返回 ${gen_result}）")
endif()

# 2) 解析 typesystem，得到模块名与 shiboken 将生成的文件列表
file(GLOB ts_files "${SHADCN_PY_GEN_DIR}/typesystem_*.xml")
list(GET ts_files 0 typesystem_file)
file(READ "${typesystem_file}" ts_content)
string(REGEX MATCH "package=\"([A-Za-z0-9_]+)\"" _tmp "${ts_content}")
set(module_name "${CMAKE_MATCH_1}")
string(TOLOWER "${module_name}" module_lower)

set(generated_files
    "${CMAKE_CURRENT_BINARY_DIR}/${module_name}/${module_lower}_module_wrapper.cpp"
    "${CMAKE_CURRENT_BINARY_DIR}/${module_name}/${module_lower}_python.h"
    "${CMAKE_CURRENT_BINARY_DIR}/${module_name}/${module_lower}_module_wrapper.h")
# value-type（POD 结构体）同样会生成 <name>_wrapper.cpp，必须一起参与编译
string(REGEX MATCHALL "<(object-type|namespace-type|value-type) name=\"[A-Za-z0-9_]+\"" type_entries "${ts_content}")
foreach(entry IN LISTS type_entries)
    string(REGEX REPLACE ".*name=\"([A-Za-z0-9_]+)\"" "\\1" type_name "${entry}")
    string(TOLOWER "${type_name}" type_lower)
    list(APPEND generated_files
        "${CMAKE_CURRENT_BINARY_DIR}/${module_name}/${type_lower}_wrapper.cpp"
        "${CMAKE_CURRENT_BINARY_DIR}/${module_name}/${type_lower}_wrapper.h")
endforeach()

# 3) shiboken 生成绑定源码并编译成扩展模块
shiboken_generator_create_binding(
    EXTENSION_TARGET "${module_name}"
    TYPESYSTEM_FILE "${typesystem_file}"
    LIBRARY_TARGET ShadcnWidgetTools::ShadcnWidgetTools
    GENERATED_SOURCES ${generated_files}
    HEADERS "${SHADCN_PY_GEN_DIR}/global.h"
    QT_MODULES Core Gui Widgets Network Svg
    SHIBOKEN_EXTRA_OPTIONS
        "-I${SHADCN_PY_GEN_DIR}"
        "-T${SHADCN_PY_GEN_DIR}"
        "-I${SHADCN_PY_HEADER_DIR}"
        ${SHADCN_PY_EXTRA_INCLUDE_ARGS}
)
target_include_directories("${module_name}" PRIVATE "${SHADCN_PY_GEN_DIR}")
# 可选 API 的头文件不在 core 安装树中；生成器、解析器和 C++ 编译器都需要它。
# 按清单展开，不为某个可选模块写专用变量或分支。
foreach(optional_header_dir IN LISTS SHADCN_PY_OPTIONAL_HEADER_DIRS)
    target_include_directories("${module_name}" PRIVATE "${optional_header_dir}")
endforeach()
foreach(optional_library IN LISTS SHADCN_PY_OPTIONAL_LIBRARIES)
    target_link_libraries("${module_name}" PRIVATE "${optional_library}")
endforeach()
target_link_libraries("${module_name}" PRIVATE Qt6::Widgets Qt6::Gui Qt6::Core)

# 4) 绑定层回调适配：std::function 不能由通用 typesystem 翻译。这个很小的
#    CPython 扩展把这些原生重载暴露给 shadcn.callbacks；不改组件库。
#    它和生成的绑定模块放在同一构建目录，bootstrap.load() 随后安装补丁。
add_library(_shadcn_callbacks MODULE callback_bridge.cpp)
target_link_libraries(_shadcn_callbacks PRIVATE
    ShadcnWidgetTools::ShadcnWidgetTools
    Qt6::Widgets Qt6::Gui Qt6::Core
    Python::Python)
if(WIN32)
    set_target_properties(_shadcn_callbacks PROPERTIES PREFIX "" SUFFIX ".pyd")
else()
    set_target_properties(_shadcn_callbacks PROPERTIES PREFIX "" SUFFIX ".so")
endif()
