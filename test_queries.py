
import unittest
import queries


class TestRoboDeliverQueries(unittest.TestCase):

    def test_q1_urgent_tasks(self):
        results = queries.g.query(queries.query_urgent)

        tasks = {
            str(row.task).split("#")[-1]
            for row in results
        }

        self.assertEqual(len(tasks), 7)
        self.assertIn("Task02", tasks)
        self.assertIn("Task17", tasks)

    def test_q2_compatible_tasks(self):
        results = queries.g.query(queries.query_compatible)

        tasks = {
            str(row.task).split("#")[-1]
            for row in results
        }

        self.assertEqual(len(tasks), 20)

    def test_q3_restricted_destinations(self):
        results = queries.g.query(queries.query_restricted)

        tasks = {
            str(row.task).split("#")[-1]
            for row in results
        }

        expected = {"Task02", "Task07", "Task18", "Task19"}

        self.assertEqual(tasks, expected)

    def test_q4_human_presence(self):
        results = queries.g.query(queries.query_human_presence)

        zones = {
            str(row.zone).split("#")[-1]
            for row in results
        }

        expected = {"GeneralWard", "Reception"}

        self.assertEqual(zones, expected)

    def test_nonexistent_task(self):
        query = """
        PREFIX hosp: <http://example.org/hospital#>

        ASK {
            hosp:Task999 a hosp:DeliveryTask .
        }
        """

        result = queries.g.query(query)

        self.assertFalse(bool(result.askAnswer))

    def test_urgent_tasks_with_restricted_destinations(self):
        query = """
        PREFIX hosp: <http://example.org/hospital#>

        SELECT DISTINCT ?task
        WHERE {
            hosp:Robot1 hosp:restrictedIn ?zone .

            ?task a hosp:DeliveryTask ;
                  hosp:hasPriority hosp:Urgent ;
                  hosp:destination ?zone .
        }
        """

        results = queries.g.query(query)

        tasks = {
            str(row.task).split("#")[-1]
            for row in results
        }

        self.assertEqual(tasks, {"Task02", "Task07"})