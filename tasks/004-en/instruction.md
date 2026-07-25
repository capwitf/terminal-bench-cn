# Add Django soft deletion and migrations

The Django project in /work currently hard-deletes Article and Comment rows. Implement a reusable abstract SoftDeleteMixin in core/models.py and apply it to both models.

It must provide indexed is_deleted and nullable deleted_at fields, a default objects manager hiding soft-deleted rows, all_objects without filtering, delete(soft=True), restore(), and a real hard delete for delete(soft=False). Create correct migrations for both apps. The verifier checks database behavior directly: hidden default visibility, unfiltered visibility, restoration, and hard deletion. Work offline using the installed Django version.
