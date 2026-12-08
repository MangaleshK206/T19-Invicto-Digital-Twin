from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / 'app.py'


def test_unit_3_renders_pwm_chart():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    navigation = app.sidebar.radio[0]
    navigation.set_value(navigation.options[3]).run()
    assert not app.exception
    titles = [chart.proto.spec for chart in app.get('plotly_chart')]
    assert any('short switching-window illustration' in title for title in titles)
    assert any('Line-to-line voltage spectrum' in title for title in titles)


def test_pending_csv_does_not_change_the_cycle_used_for_configuration():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.sidebar.selectbox[0].set_value('Custom CSV').run()
    navigation = app.sidebar.radio[0]
    navigation.set_value(navigation.options[5]).run()
    mode = next(radio for radio in app.radio if radio.label == 'Select configuration mode')
    mode.set_value('Experiment mode').run()
    next(widget for widget in app.number_input if widget.label == 'Vehicle mass (kg)').set_value(1900)
    next(button for button in app.button if button.label.startswith('Apply parameters')).click().run()
    assert not app.exception
    assert not app.error
    assert app.session_state.cfg['vehicle']['mass_kg'] == 1900
    assert app.session_state.summary['cycle'].startswith('MIDC')
    mode = next(radio for radio in app.radio if radio.label == 'Select configuration mode')
    mode.set_value('Reference mode').run()
    assert not app.exception
    assert app.session_state.summary['cycle'].startswith('MIDC')


def test_restore_defaults_resets_configuration_mode_across_screens():
    app=AppTest.from_file(str(APP), default_timeout=30).run()
    navigation=app.sidebar.radio[0]
    navigation.set_value(navigation.options[5]).run()
    app.radio(key='configuration_mode_control').set_value('Experiment mode').run()
    navigation=app.sidebar.radio[0]
    navigation.set_value(navigation.options[6]).run()
    app.sidebar.button[1].click().run()
    navigation=app.sidebar.radio[0]
    navigation.set_value(navigation.options[5]).run()
    assert not app.exception
    assert app.radio(key='configuration_mode_control').value == 'Reference mode'
    assert all(widget.disabled for widget in app.number_input)
