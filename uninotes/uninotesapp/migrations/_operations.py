from django.db import migrations


class AddSharedField(migrations.AddField):
    # Either 0019 branch may have created this field. Rolling back one branch
    # cannot safely remove it because the other branch may still require it.
    reversible = False

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        model_state = from_state.models[app_label, self.model_name_lower]
        if self.name not in model_state.fields:
            super().database_forwards(app_label, schema_editor, from_state, to_state)
