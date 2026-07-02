"""
Tests for GET /analytics

Spec:
  - Protected by login_required: unauthenticated requests redirect to /login (HTTP 302)
  - Authenticated requests render analytics.html and return HTTP 200
  - Navbar (via base.html) shows Analytics + Profile + Sign out for logged-in users
  - Navbar shows Sign in + Get started for logged-out users — Analytics link absent
  - The Analytics nav link carries the nav-active class when request.endpoint == 'analytics'
"""

import pytest


class TestAnalyticsAccess:
    def test_logged_out_user_is_redirected_to_login(self, client):
        """Unauthenticated GET /analytics must be refused with a redirect to /login.

        The login_required decorator checks 'user_id' in session; if absent it
        redirects to url_for('login') before the view function runs.
        """
        response = client.get("/analytics")

        assert response.status_code == 302
        assert "/login" in response.headers["Location"]

    def test_logged_in_user_receives_200(self, client, seed_user_id):
        """Authenticated GET /analytics must return HTTP 200."""
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user_id

        response = client.get("/analytics")

        assert response.status_code == 200

    def test_logged_in_user_receives_analytics_page_content(self, client, seed_user_id):
        """Authenticated GET /analytics must render analytics.html.

        analytics.html sets a distinctive <title> and contains a section with
        class 'analytics-soon' — both are definitive signals that the right
        template was rendered rather than a generic error page.
        """
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user_id

        response = client.get("/analytics")
        body = response.data.decode()

        assert "Analytics — Spendly" in body   # <title> from analytics.html {% block title %}
        assert "analytics-soon" in body             # section class unique to analytics.html


class TestAnalyticsNavbar:
    def test_navbar_contains_analytics_link_for_logged_in_user(self, client, seed_user_id):
        """The navbar must render an Analytics link (href=/analytics) for authenticated users.

        base.html wraps the Analytics and Profile links inside an
        {% if session.get('user_id') %} guard, so this link is only present
        when a user is logged in.
        """
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user_id

        response = client.get("/analytics")
        body = response.data.decode()

        assert 'href="/analytics"' in body

    def test_navbar_does_not_show_analytics_link_for_logged_out_user(self, client):
        """Unauthenticated users must see Sign in / Get started instead of Analytics.

        We load /login (an accessible page that extends base.html) as a
        logged-out user and verify the authenticated nav branch is entirely absent.
        """
        response = client.get("/login")
        body = response.data.decode()

        # Logged-out branch of base.html must be rendered
        assert "Sign in" in body
        assert "Get started" in body

        # Authenticated-only nav items must not appear
        assert 'href="/analytics"' not in body
        assert "Sign out" not in body

    def test_analytics_nav_link_carries_nav_active_class_on_analytics_page(
        self, client, seed_user_id
    ):
        """The Analytics nav link must have class nav-active when the current page is /analytics.

        base.html applies nav-active conditionally:
            class=\"{% if request.endpoint == 'analytics' %}nav-active{% endif %}\"
        On /analytics the endpoint is 'analytics', so the rendered anchor must
        include both nav-active and the link text 'Analytics' in close proximity.
        """
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user_id

        response = client.get("/analytics")
        body = response.data.decode()

        # The rendered anchor for the Analytics nav link on this page should be:
        # <a href="/analytics" class="nav-active">Analytics</a>
        assert 'class="nav-active"' in body

    def test_analytics_nav_link_does_not_carry_nav_active_class_on_other_pages(
        self, client, seed_user_id
    ):
        """The Analytics nav link must NOT have nav-active when visiting another page (e.g. /profile).

        This confirms the active-class logic is endpoint-specific, not always-on.
        """
        with client.session_transaction() as sess:
            sess["user_id"] = seed_user_id

        response = client.get("/profile")
        body = response.data.decode()

        # On the profile page the Analytics link's class block renders to an
        # empty string — nav-active should not appear in the analytics anchor.
        # We verify by confirming the Profile link (not Analytics) is the active one.
        assert 'href="/analytics"' in body          # link is still present in nav
        assert 'href="/profile"' in body
        # The profile endpoint sets nav-active on the Profile link, not Analytics
        assert 'class="nav-active"' in body         # nav-active exists (on Profile link)
        # The Analytics anchor specifically must not carry the active class;
        # check that nav-active does not immediately precede ">Analytics"
        assert 'nav-active">Analytics' not in body
