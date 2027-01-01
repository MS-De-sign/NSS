cmake_minimum_required(VERSION 3.20)

project(NSS VERSION 1.4.29 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(NSS_BUILD_TESTS "Build NSS unit tests" ON)
if(DEFINED NEUROFS_BUILD_TESTS)
    set(NSS_BUILD_TESTS "${NEUROFS_BUILD_TESTS}")
endif()

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/third_party/sqlite/sqlite3.c")
    add_library(neurofs_sqlite STATIC third_party/sqlite/sqlite3.c)
    target_include_directories(neurofs_sqlite PUBLIC third_party/sqlite)
    if(MSVC)
        target_compile_definitions(neurofs_sqlite PRIVATE _CRT_SECURE_NO_WARNINGS)
    endif()
    set(NEUROFS_SQLITE_TARGET neurofs_sqlite)
else()
    find_package(SQLite3 REQUIRED)
    set(NEUROFS_SQLITE_TARGET SQLite::SQLite3)
endif()

add_library(neurofs_core
    src/database.cpp
)
target_include_directories(neurofs_core PUBLIC include)
target_link_libraries(neurofs_core PUBLIC ${NEUROFS_SQLITE_TARGET})

if(MSVC)
    target_compile_options(neurofs_core PRIVATE /W4 /permissive-)
else()
    target_compile_options(neurofs_core PRIVATE -Wall -Wextra -Wpedantic)
endif()

add_executable(nss src/main.cpp)
target_link_libraries(nss PRIVATE neurofs_core)
if(MSVC)
    target_compile_options(nss PRIVATE /utf-8)
endif()
if(WIN32)
    set(NSS_LEGACY_EXECUTABLE "neurofs.exe")
else()
    set(NSS_LEGACY_EXECUTABLE "neurofs")
endif()
add_custom_command(
    TARGET nss POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
            $<TARGET_FILE:nss>
            $<TARGET_FILE_DIR:nss>/${NSS_LEGACY_EXECUTABLE}
    COMMENT "Creating the legacy NeuroFS executable alias"
)

if(NSS_BUILD_TESTS)
    enable_testing()
    add_executable(neurofs_tests tests/database_tests.cpp)
    target_link_libraries(neurofs_tests PRIVATE neurofs_core)
    add_test(NAME neurofs_tests COMMAND neurofs_tests)

    find_package(Python3 COMPONENTS Interpreter QUIET)
    if(Python3_Interpreter_FOUND)
        add_test(
            NAME nss_learning_evaluation_tests
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/learning_evaluation_tests.py
        )
        add_test(
            NAME neurofs_visualizer_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/visualizer_tests.py
        )
        add_test(
            NAME neurofs_mcp_tests
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/mcp_server_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME nss_qualifier_tests
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/qualifier_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_ingest_tests
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/ingest_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_answer_tests
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/answer_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME nss_language_tests
            COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/language_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_activation_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/activation_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_database_admin_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/database_admin_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_learn_batch_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/learn_batch_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_benchmark_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/benchmark_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_release_e2e_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/release_e2e_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_package_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/package_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        add_test(
            NAME neurofs_migration_081_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/migration_08_tests.py
                    --neurofs $<TARGET_FILE:nss>
        )
        if(WIN32)
            set(NEUROFS_MCP_LAUNCHER ${CMAKE_CURRENT_SOURCE_DIR}/scripts/start-mcp.ps1)
        else()
            set(NEUROFS_MCP_LAUNCHER ${CMAKE_CURRENT_SOURCE_DIR}/scripts/start-mcp.sh)
        endif()
        add_test(
            NAME neurofs_mcp_launcher_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_CURRENT_SOURCE_DIR}/tests/mcp_launcher_tests.py
                    --neurofs $<TARGET_FILE:nss>
                    --launcher ${NEUROFS_MCP_LAUNCHER}
        )
    endif()
endif()
