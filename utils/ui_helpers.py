"""Shared Streamlit UI helpers."""
import streamlit as st
from security.permissions import has_permission


def require_login() -> dict:
    user = st.session_state.get("user")
    if not user:
        st.warning("Please sign in on the main page to access this module.")
        st.stop()
    return user


def user_can(permission: str) -> bool:
    user = st.session_state.get("user")
    if not user:
        return False
    return has_permission(user["role_code"], permission)


def get_lang() -> str:
    return st.session_state.get("lang", "EN")
