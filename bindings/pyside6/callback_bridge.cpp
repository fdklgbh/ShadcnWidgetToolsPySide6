// Binding-layer adapters for the four C++ std::function hooks that the
// generic shiboken typesystem cannot translate.  Nothing in the component
// library changes: the native methods and structs below are the upstream
// v1.8.5 public API.
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include <ShadDataTable.h>
#include <ShadDatePicker.h>
#include <ShadTabView.h>
#include <ShadToaster.h>

#include <QDate>
#include <QWidget>

#include <climits>
#include <functional>
#include <memory>
#include <new>
#include <utility>

namespace {

// Keep a Python callback alive for exactly as long as a std::function that
// references it.  Copies of a std::function share this state through a
// shared_ptr, so ShadToastOptions copies keep working as well.
struct PyCallback final {
    PyObject *callable;

    explicit PyCallback(PyObject *fn) : callable(Py_NewRef(fn)) {}
    PyCallback(const PyCallback &) = delete;
    PyCallback &operator=(const PyCallback &) = delete;

    ~PyCallback() { release(); }

    void release() noexcept
    {
        PyObject *fn = callable;
        callable = nullptr;
        if (!fn || !Py_IsInitialized())
            return;
        PyGILState_STATE state = PyGILState_Ensure();
        Py_DECREF(fn);
        PyGILState_Release(state);
    }
};

// Qt may invoke a callback from C++ without the GIL held.  This helper must
// be called with the GIL and turns a returned Python integer pointer into a
// native pointer.  Python exceptions become unraisable and never cross C++.
void *pointerResult(PyObject *callable, PyObject *result) noexcept
{
    if (!result) {
        PyErr_WriteUnraisable(callable);
        return nullptr;
    }
    void *pointer = nullptr;
    if (result != Py_None) {
        pointer = PyLong_AsVoidPtr(result);
        if (!pointer && PyErr_Occurred()) {
            PyErr_WriteUnraisable(callable);
            pointer = nullptr;
        }
    }
    Py_DECREF(result);
    return pointer;
}

PyObject *setRowDetailFactory(PyObject *, PyObject *args)
{
    PyObject *pointerObject = nullptr;
    PyObject *callback = Py_None;
    if (!PyArg_ParseTuple(args, "OO:_set_row_detail_factory", &pointerObject, &callback))
        return nullptr;
    void *pointer = PyLong_AsVoidPtr(pointerObject);
    if (!pointer && PyErr_Occurred())
        return nullptr;
    if (!pointer) {
        PyErr_SetString(PyExc_ValueError, "table pointer must be nonzero");
        return nullptr;
    }
    auto *table = static_cast<ShadDataTable *>(pointer);
    if (callback == Py_None) {
        table->setRowDetailFactory({});
        Py_RETURN_NONE;
    }
    if (!PyCallable_Check(callback)) {
        PyErr_SetString(PyExc_TypeError, "factory must be callable or None");
        return nullptr;
    }
    try {
        auto state = std::make_shared<PyCallback>(callback);
        std::function<QWidget *(int)> bridge = [state](int row) -> QWidget * {
            if (!Py_IsInitialized())
                return nullptr;
            PyGILState_STATE gil = PyGILState_Ensure();
            PyObject *argument = PyLong_FromLong(row);
            void *pointer = nullptr;
            if (argument) {
                pointer = pointerResult(state->callable,
                                        PyObject_CallOneArg(state->callable, argument));
                Py_DECREF(argument);
            } else if (PyErr_Occurred()) {
                PyErr_WriteUnraisable(state->callable);
            }
            PyGILState_Release(gil);
            return static_cast<QWidget *>(pointer);
        };
        table->setRowDetailFactory(bridge);
    } catch (const std::bad_alloc &) {
        return PyErr_NoMemory();
    }
    Py_RETURN_NONE;
}

PyObject *setTabDetachHandler(PyObject *, PyObject *args)
{
    PyObject *pointerObject = nullptr;
    PyObject *callback = Py_None;
    if (!PyArg_ParseTuple(args, "OO:_set_tab_detach_handler", &pointerObject, &callback))
        return nullptr;
    void *pointer = PyLong_AsVoidPtr(pointerObject);
    if (!pointer && PyErr_Occurred())
        return nullptr;
    if (!pointer) {
        PyErr_SetString(PyExc_ValueError, "tab view pointer must be nonzero");
        return nullptr;
    }
    auto *view = static_cast<ShadTabView *>(pointer);
    if (callback == Py_None) {
        view->setDetachHandler({});
        Py_RETURN_NONE;
    }
    if (!PyCallable_Check(callback)) {
        PyErr_SetString(PyExc_TypeError, "handler must be callable or None");
        return nullptr;
    }
    try {
        auto state = std::make_shared<PyCallback>(callback);
        ShadTabView::DetachHandler bridge = [state](ShadTabView *source) -> ShadTabView * {
            if (!Py_IsInitialized())
                return nullptr;
            PyGILState_STATE gil = PyGILState_Ensure();
            PyObject *argument = PyLong_FromVoidPtr(source);
            void *target = nullptr;
            if (argument) {
                target = pointerResult(state->callable,
                                       PyObject_CallOneArg(state->callable, argument));
                Py_DECREF(argument);
            } else if (PyErr_Occurred()) {
                PyErr_WriteUnraisable(state->callable);
            }
            PyGILState_Release(gil);
            return static_cast<ShadTabView *>(target);
        };
        view->setDetachHandler(bridge);
    } catch (const std::bad_alloc &) {
        return PyErr_NoMemory();
    }
    Py_RETURN_NONE;
}

PyObject *addDatePreset(PyObject *, PyObject *args)
{
    PyObject *pointerObject = nullptr;
    const char *text = nullptr;
    PyObject *callback = nullptr;
    if (!PyArg_ParseTuple(args, "OsO:_add_date_preset", &pointerObject, &text, &callback))
        return nullptr;
    void *pointer = PyLong_AsVoidPtr(pointerObject);
    if (!pointer && PyErr_Occurred())
        return nullptr;
    if (!pointer) {
        PyErr_SetString(PyExc_ValueError, "date picker pointer must be nonzero");
        return nullptr;
    }
    if (!PyCallable_Check(callback)) {
        PyErr_SetString(PyExc_TypeError, "resolver must be callable");
        return nullptr;
    }
    auto *picker = static_cast<ShadDatePicker *>(pointer);
    try {
        auto state = std::make_shared<PyCallback>(callback);
        std::function<std::pair<QDate, QDate>()> bridge = [state]() -> std::pair<QDate, QDate> {
            if (!Py_IsInitialized())
                return {};
            PyGILState_STATE gil = PyGILState_Ensure();
            PyObject *result = PyObject_CallNoArgs(state->callable);
            if (!result) {
                PyErr_WriteUnraisable(state->callable);
                PyGILState_Release(gil);
                return {};
            }
            if (!PyTuple_Check(result) || PyTuple_GET_SIZE(result) != 2 ||
                !PyLong_Check(PyTuple_GET_ITEM(result, 0)) ||
                !PyLong_Check(PyTuple_GET_ITEM(result, 1))) {
                PyErr_SetString(PyExc_TypeError, "date resolver adapter must return two integers");
                PyErr_WriteUnraisable(state->callable);
                Py_DECREF(result);
                PyGILState_Release(gil);
                return {};
            }
            long long first = PyLong_AsLongLong(PyTuple_GET_ITEM(result, 0));
            long long second = first == -1 && PyErr_Occurred() ? 0 : PyLong_AsLongLong(PyTuple_GET_ITEM(result, 1));
            if (PyErr_Occurred()) {
                PyErr_WriteUnraisable(state->callable);
                Py_DECREF(result);
                PyGILState_Release(gil);
                return {};
            }
            Py_DECREF(result);
            PyGILState_Release(gil);
            return {QDate::fromJulianDay(first), QDate::fromJulianDay(second)};
        };
        picker->addPreset(QString::fromUtf8(text), bridge);
    } catch (const std::bad_alloc &) {
        return PyErr_NoMemory();
    }
    Py_RETURN_NONE;
}

// The exact target type stored in the native std::function.  ShadToastOptions
// copies this callable (and its shared callback state) by value.
struct ToastAction final {
    std::shared_ptr<PyCallback> state;

    void operator()() const
    {
        if (!state || !Py_IsInitialized())
            return;
        PyGILState_STATE gil = PyGILState_Ensure();
        PyObject *result = PyObject_CallNoArgs(state->callable);
        if (!result)
            PyErr_WriteUnraisable(state->callable);
        else
            Py_DECREF(result);
        PyGILState_Release(gil);
    }
};

PyObject *setToastAction(PyObject *, PyObject *args)
{
    PyObject *pointerObject = nullptr;
    PyObject *callback = Py_None;
    if (!PyArg_ParseTuple(args, "OO:_set_toast_action", &pointerObject, &callback))
        return nullptr;
    void *pointer = PyLong_AsVoidPtr(pointerObject);
    if (!pointer && PyErr_Occurred())
        return nullptr;
    if (!pointer) {
        PyErr_SetString(PyExc_ValueError, "toast options pointer must be nonzero");
        return nullptr;
    }
    auto *options = static_cast<ShadToastOptions *>(pointer);
    if (callback == Py_None) {
        options->onAction = nullptr;
        Py_RETURN_NONE;
    }
    if (!PyCallable_Check(callback)) {
        PyErr_SetString(PyExc_TypeError, "onAction must be callable or None");
        return nullptr;
    }
    try {
        options->onAction = ToastAction{std::make_shared<PyCallback>(callback)};
    } catch (const std::bad_alloc &) {
        return PyErr_NoMemory();
    }
    Py_RETURN_NONE;
}

PyObject *getToastAction(PyObject *, PyObject *args)
{
    PyObject *pointerObject = nullptr;
    if (!PyArg_ParseTuple(args, "O:_get_toast_action", &pointerObject))
        return nullptr;
    void *pointer = PyLong_AsVoidPtr(pointerObject);
    if (!pointer && PyErr_Occurred())
        return nullptr;
    if (!pointer) {
        PyErr_SetString(PyExc_ValueError, "toast options pointer must be nonzero");
        return nullptr;
    }
    auto *options = static_cast<ShadToastOptions *>(pointer);
    if (const ToastAction *action = options->onAction.target<ToastAction>()) {
        if (action->state && action->state->callable)
            return Py_NewRef(action->state->callable);
    }
    Py_RETURN_NONE;
}

PyMethodDef methods[] = {
    {"_set_row_detail_factory", setRowDetailFactory, METH_VARARGS, nullptr},
    {"_set_tab_detach_handler", setTabDetachHandler, METH_VARARGS, nullptr},
    {"_add_date_preset", addDatePreset, METH_VARARGS, nullptr},
    {"_set_toast_action", setToastAction, METH_VARARGS, nullptr},
    {"_get_toast_action", getToastAction, METH_VARARGS, nullptr},
    {nullptr, nullptr, 0, nullptr},
};

PyModuleDef moduleDefinition = {
    PyModuleDef_HEAD_INIT,
    "_shadcn_callbacks",
    "C++ std::function bridges for the ShadcnWidgetTools shiboken module.",
    -1,
    methods,
};

} // namespace

PyMODINIT_FUNC PyInit__shadcn_callbacks(void)
{
    return PyModule_Create(&moduleDefinition);
}
