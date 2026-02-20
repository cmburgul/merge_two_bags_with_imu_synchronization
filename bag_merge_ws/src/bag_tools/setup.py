from setuptools import setup

package_name = 'bag_tools'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='User',
    maintainer_email='user@example.com',
    description='Tools for reading and merging ROS2 bags with custom messages',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'test_read_bags = bag_tools.test_read_bags:main',
            'test_all_topics = bag_tools.test_all_topics:main',
            'merge_bags = bag_tools.merge_bags:main',
            'filter_bag = bag_tools.filter_bag:main',
        ],
    },
)
